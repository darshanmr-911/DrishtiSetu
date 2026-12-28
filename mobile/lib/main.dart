import 'package:material_ui/material_ui.dart';
import 'package:image_picker/image_picker.dart';

import 'dart:async';

import 'outbox.dart';

import 'api.dart';

void main() => runApp(const NetraSetu());

class NetraSetu extends StatelessWidget {
  const NetraSetu({super.key});
  @override
  Widget build(BuildContext context) => MaterialApp(
    theme: ThemeData(
      colorSchemeSeed: const Color(0xff00695c),
      useMaterial3: true,
    ),
    home: const Screening(),
  );
}

class Screening extends StatefulWidget {
  const Screening({super.key});
  @override
  State<Screening> createState() => _ScreeningState();
}

class _ScreeningState extends State<Screening> {
  final name = TextEditingController(),
      password = TextEditingController(),
      alias = TextEditingController();
  Api? api;
  Outbox? box;
  Timer? retry;
  int pending = 0;
  List<Map<String, Object?>> visits = [];

  bool busy = false, consent = false;
  String status = '';
  XFile? left, right;
  int language = 0;
  String tr(String en, String hi, String kn) => [en, hi, kn][language];

  @override
  void dispose() {
    retry?.cancel();
    box?.db.close();
    name.dispose();
    password.dispose();
    alias.dispose();
    super.dispose();
  }

  Future<void> run(Future<void> Function() task) async {
    setState(() {
      busy = true;
      status = '';
    });
    try {
      await task();
    } on StateError catch (e) {
      status = e.message;
    } catch (_) {
      status = 'Connection or device error. Try again.';
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> signIn() async {
    final session = await Api.login(name.text.trim(), password.text);
    password.clear();
    box = await Outbox.open(session);
    api = session;
    retry = Timer.periodic(const Duration(minutes: 2), (_) {
      if (mounted && !busy && pending > 0) run(sync);
    });
    await refresh();
    if (pending > 0) await sync();
  }

  Future<void> refresh() async {
    pending = await box!.pending();
    visits = await box!.history();
  }

  Future<void> sync() async {
    try {
      await box!.flush(summary);
      status = 'Synchronized';
    } finally {
      await refresh();
    }
  }

  Future<void> save() async {
    await box!.add(alias.text.trim(), [
      if (left != null) await left!.readAsBytes(),
      if (right != null) await right!.readAsBytes(),
    ]);
    alias.clear();
    consent = false;
    left = right = null;
    await refresh();
    await sync();
  }

  String summary(Map<String, dynamic> report) {
    return (report['eyes'] as List)
        .map((eye) {
          final result = eye['aiResult'];
          final message = result == null
              ? eye['quality']['message']
              : 'Grade ${result['predictedLevel']}/4 · ${(result['confidence'] * 100).toStringAsFixed(1)}%';
          return "${eye['eye']} · $message";
        })
        .join('\n');
  }

  Widget pick(bool first) {
    final file = first ? left : right;
    return OutlinedButton.icon(
      icon: Icon(file == null ? Icons.image_outlined : Icons.check_circle),
      label: Text(
        first
            ? tr('Left eye', 'बाईं आँख', 'ಎಡ ಕಣ್ಣು')
            : tr('Right eye', 'दाईं आँख', 'ಬಲ ಕಣ್ಣು'),
      ),
      onPressed: () => run(() async {
        final image = await ImagePicker().pickImage(
          source: ImageSource.gallery,
        );
        if (image == null) return;
        if (await image.length() > 12 * 1024 * 1024) {
          throw StateError('Image exceeds 12 MiB');
        }
        if (first) {
          left = image;
        } else {
          right = image;
        }
      }),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('NetraSetu'),
        actions: [
          DropdownButton<int>(
            value: language,
            items: [
              for (final item in ['English', 'हिन्दी', 'ಕನ್ನಡ'].indexed)
                DropdownMenuItem(value: item.$1, child: Text(item.$2)),
            ],
            onChanged: (v) => setState(() => language = v!),
          ),
          if (api != null)
            IconButton(
              tooltip: 'Sign out',
              icon: const Icon(Icons.logout),
              onPressed: busy
                  ? null
                  : () => setState(() {
                      retry?.cancel();
                      box?.db.close();
                      box = null;
                      visits = [];
                      pending = 0;
                      api = null;
                      alias.clear();
                      left = right = null;
                      consent = false;
                      status = '';
                    }),
            ),
        ],
      ),
      body: SafeArea(
        child: AbsorbPointer(
          absorbing: busy,
          child: ListView(
            padding: const EdgeInsets.all(22),
            children: [
              const Text(
                'Research prototype · Synthetic records only',
                style: TextStyle(fontWeight: FontWeight.bold),
              ),
              const SizedBox(height: 24),
              if (api == null) ...[
                TextField(
                  controller: name,
                  decoration: InputDecoration(
                    labelText: tr('Username', 'उपयोगकर्ता', 'ಬಳಕೆದಾರ'),
                  ),
                ),
                TextField(
                  controller: password,
                  obscureText: true,
                  decoration: InputDecoration(
                    labelText: tr('Password', 'पासवर्ड', 'ಗುಪ್ತಪದ'),
                  ),
                ),
                const SizedBox(height: 24),
                FilledButton(
                  onPressed: () => run(signIn),
                  child: Text(tr('Sign in', 'लॉग इन', 'ಲಾಗಿನ್')),
                ),
              ] else ...[
                TextField(
                  controller: alias,
                  onChanged: (_) => setState(() {}),
                  decoration: InputDecoration(
                    labelText: tr('Patient alias', 'रोगी कोड', 'ರೋಗಿಯ ಕೋಡ್'),
                  ),
                ),
                CheckboxListTile(
                  contentPadding: EdgeInsets.zero,
                  value: consent,
                  onChanged: (v) => setState(() => consent = v!),
                  title: Text(
                    tr(
                      'Consent recorded',
                      'सहमति दर्ज है',
                      'ಒಪ್ಪಿಗೆ ದಾಖಲಿಸಲಾಗಿದೆ',
                    ),
                  ),
                ),
                const Text(
                  'Optional · Select both fundus camera images. No ordinary phone photos.',
                ),
                pick(true),
                pick(false),
                FilledButton(
                  onPressed:
                      consent &&
                          alias.text.trim().isNotEmpty &&
                          (left == null) == (right == null)
                      ? () => run(save)
                      : null,
                  child: Text(tr('Save', 'सहेजें', 'ಉಳಿಸಿ')),
                ),
              ],
              if (api != null) ...[
                OutlinedButton(
                  onPressed: () => run(sync),
                  child: Text('Sync · $pending pending'),
                ),
                const Text(
                  'Offline AI unavailable. Pending uploads have no grade or attention map.',
                ),
                for (final visit in visits)
                  ListTile(
                    title: Text(visit['alias'] as String),
                    subtitle: Text(
                      "${visit['created']}\n${visit['result'] ?? 'Pending'}",
                    ),
                  ),
              ],
              if (busy) const LinearProgressIndicator(),
              Semantics(
                liveRegion: true,
                child: Text(
                  status,
                  style: Theme.of(context).textTheme.titleMedium,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
