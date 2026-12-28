import 'package:material_ui/material_ui.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:netrasetu/main.dart';

void main() {
  testWidgets('login gates clinical fields and switches language', (
    tester,
  ) async {
    await tester.pumpWidget(const NetraSetu());
    expect(find.text('Sign in'), findsOneWidget);
    expect(find.byType(CheckboxListTile), findsNothing);
    await tester.tap(find.text('English'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('ಕನ್ನಡ').last);
    await tester.pumpAndSettle();
    expect(find.text('ಲಾಗಿನ್'), findsOneWidget);
  });
}
