import 'dart:convert';
import 'dart:typed_data';

import 'package:http/http.dart' as http;

class Api {
  final Uri root;
  final String token, account;
  Api(this.root, this.token, this.account);

  static Future<Api> login(String username, String password) async {
    final uri = Uri.parse(const String.fromEnvironment('API_URL'));
    if (uri.scheme != 'https' || uri.host.isEmpty || uri.userInfo.isNotEmpty) {
      throw StateError('Configure an HTTPS API_URL');
    }
    final response = await http
        .post(
          uri.resolve('/api/v1/login'),
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode({'username': username, 'password': password}),
        )
        .timeout(const Duration(seconds: 15));
    final data = decode(response);
    if (!['worker', 'ophthalmologist'].contains(data['role'])) {
      throw StateError('Clinical role required');
    }
    return Api(
      uri,
      data['access_token'],
      '${uri.origin}/${data['facility']}/${data['account']}',
    );
  }

  static Map<String, dynamic> decode(http.Response response) {
    if (response.statusCode == 401) throw StateError('Sign in again');
    if (response.statusCode == 409) {
      throw StateError('Record conflict. Review required.');
    }
    if (response.statusCode == 503) {
      throw StateError('Service unavailable. No new grade.');
    }
    if (response.statusCode >= 400) {
      throw StateError('Request failed (${response.statusCode})');
    }
    return jsonDecode(utf8.decode(response.bodyBytes));
  }

  Map<String, String> get headers => {'Authorization': 'Bearer $token'};

  Future<void> register(String id, String alias) async {
    decode(
      await http
          .post(
            root.resolve('/api/v1/patients'),
            headers: {...headers, 'Content-Type': 'application/json'},
            body: jsonEncode({'id': id, 'alias': alias, 'consent': true}),
          )
          .timeout(const Duration(seconds: 20)),
    );
  }

  Future<Map<String, dynamic>> upload(
    String id,
    String exam,
    Uint8List left,
    Uint8List right,
  ) async {
    final req =
        http.MultipartRequest(
            'PUT',
            root.resolve('/api/v1/patients/$id/exams/$exam'),
          )
          ..headers.addAll(headers)
          ..followRedirects = false
          ..files.add(
            http.MultipartFile.fromBytes('left', left, filename: 'left'),
          )
          ..files.add(
            http.MultipartFile.fromBytes('right', right, filename: 'right'),
          );
    return decode(
      await req
          .send()
          .then(http.Response.fromStream)
          .timeout(const Duration(minutes: 2)),
    );
  }
}
