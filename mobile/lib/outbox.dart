import "dart:convert";
import 'dart:math';
import 'dart:typed_data';

import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:path/path.dart';
import 'package:sqflite_sqlcipher/sqflite.dart';
import 'package:uuid/uuid.dart';

import 'api.dart';

class Outbox {
  final Database db;
  final Api api;
  Outbox(this.db, this.api);

  static Future<Outbox> open(Api api) async {
    const storage = FlutterSecureStorage();
    var key = await storage.read(key: 'registry');
    if (key == null) {
      final rng = Random.secure();
      key = base64Url.encode(List.generate(32, (_) => rng.nextInt(256)));
      await storage.write(key: 'registry', value: key);
    }
    final db = await openDatabase(
      join(await getDatabasesPath(), 'registry.db'),
      password: key,
      version: 1,
      onCreate: (db, _) async {
        await db.execute(
          'CREATE TABLE visits(id TEXT PRIMARY KEY, owner TEXT, alias TEXT, exam TEXT, created TEXT, result TEXT)',
        );
        await db.execute(
          'CREATE TABLE chunks(id TEXT, side INTEGER, part INTEGER, data BLOB, PRIMARY KEY(id,side,part))',
        );
      },
    );
    return Outbox(db, api);
  }

  Future<void> add(String alias, List<Uint8List> images) async {
    if (images.isNotEmpty && images.length != 2) {
      throw ArgumentError('Expected both eyes');
    }
    final id = const Uuid().v4();
    await db.transaction((tx) async {
      await tx.insert('visits', {
        'id': id,
        'owner': api.account,
        'alias': alias,
        'exam': images.isEmpty ? null : const Uuid().v4(),
        'created': DateTime.now().toUtc().toIso8601String(),
      });
      // Bound each row below the Android cursor window limit.
      for (final (side, image) in images.indexed) {
        const size = 256 * 1024;
        for (int i = 0; i < image.length; i += size) {
          await tx.insert('chunks', {
            'id': id,
            'side': side,
            'part': i,
            'data': Uint8List.sublistView(
              image,
              i,
              min(image.length, i + size),
            ),
          });
        }
      }
    });
  }

  Future<Uint8List> image(String id, int side) async {
    final buffer = BytesBuilder(copy: false);
    final parts = await db.query(
      'chunks',
      where: 'id=? AND side=?',
      whereArgs: [id, side],
      orderBy: 'part',
    );
    for (final row in parts) {
      buffer.add(row['data'] as Uint8List);
    }
    return buffer.takeBytes();
  }

  Future<List<Map<String, Object?>>> history() => db.query(
    'visits',
    where: 'owner=?',
    whereArgs: [api.account],
    orderBy: 'created DESC',
    limit: 50,
  );

  Future<int> pending() async =>
      (await db.rawQuery(
            'SELECT COUNT(*) AS n FROM visits WHERE owner=? AND result IS NULL',
            [api.account],
          )).single['n']
          as int;

  Future<void> flush(String Function(Map<String, dynamic>) summarize) async {
    final queue = await db.query(
      'visits',
      where: 'owner=? AND result IS NULL',
      whereArgs: [api.account],
      orderBy: 'created',
    );
    Object? failure;
    for (final row in queue) {
      final id = row['id'] as String;
      try {
        await api.register(id, row['alias'] as String);
        final exam = row['exam'] as String?;
        final result = exam == null
            ? 'Registered'
            : summarize(
                await api.upload(
                  id,
                  exam,
                  await image(id, 0),
                  await image(id, 1),
                ),
              );
        await db.transaction((tx) async {
          await tx.update(
            'visits',
            {'result': result},
            where: 'id=?',
            whereArgs: [id],
          );
          await tx.delete('chunks', where: 'id=?', whereArgs: [id]);
        });
      } on StateError catch (error) {
        if (error.message == 'Sign in again') rethrow;
        failure = error;
      }
    }
    if (failure != null) throw failure;
  }
}
