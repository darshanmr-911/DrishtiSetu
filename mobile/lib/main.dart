import 'package:material_ui/material_ui.dart';
import 'package:image_picker/image_picker.dart';
import 'package:uuid/uuid.dart';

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
  bool busy = false, consent = false;
  String status = '';
  XFile? left, right;
  int language = 0;
  String tr(String en, String hi, String kn) => [en, hi, kn][language];

  @override
  void dispose() {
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
    api = session;
  }

  Future<void> save() async {
    final id = const Uuid().v4();
    await api!.register(id, alias.text.trim());
    status = 'Registered';
    if (left != null && right != null) {
      final report = await api!.upload(
        id,
        const Uuid().v4(),
        await left!.readAsBytes(),
        await right!.readAsBytes(),
      );
      status = summary(report);
    }
    alias.clear();
    consent = false;
    left = right = null;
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
