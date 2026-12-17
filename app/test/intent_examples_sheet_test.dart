import 'package:app/screens/assistant_screen.dart';
import 'package:app/screens/intent_examples_sheet.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('assistant opens the intent examples from quick prompts', (
    tester,
  ) async {
    await tester.pumpWidget(
      const MaterialApp(home: Scaffold(body: AssistantScreen())),
    );

    await tester.tap(find.text('Khám phá 100 intent').first);
    await tester.pumpAndSettle();

    expect(find.text('100 câu mẫu'), findsOneWidget);
    expect(find.text('Tìm intent hoặc câu ví dụ'), findsOneWidget);
  });

  testWidgets('shows all examples, filters by category and selects a prompt', (
    tester,
  ) async {
    String? selectedExample;
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: Builder(
            builder: (context) => TextButton(
              onPressed: () {
                showModalBottomSheet<void>(
                  context: context,
                  isScrollControlled: true,
                  builder: (_) => IntentExamplesSheet(
                    onUseExample: (example) => selectedExample = example,
                  ),
                );
              },
              child: const Text('Open examples'),
            ),
          ),
        ),
      ),
    );

    await tester.tap(find.text('Open examples'));
    await tester.pumpAndSettle();
    expect(find.text('100 câu mẫu'), findsOneWidget);
    final searchField = find.byType(TextField);
    await tester.enterText(searchField, 'finance.add_expense');
    await tester.pumpAndSettle();
    expect(find.text('1 câu mẫu'), findsOneWidget);
    expect(find.text('finance.add_expense').last, findsOneWidget);
    await tester.enterText(searchField, '');
    await tester.pumpAndSettle();

    await tester.tap(find.text('Công việc'));
    await tester.pumpAndSettle();
    expect(find.text('42 câu mẫu'), findsOneWidget);
    expect(find.text('finance.add_expense'), findsNothing);

    await tester.enterText(searchField, 'task.delete_event');
    await tester.pumpAndSettle();
    expect(find.text('1 câu mẫu'), findsOneWidget);
    await tester.tap(find.text('Dùng câu mẫu'));
    await tester.pumpAndSettle();

    expect(selectedExample, 'Hủy lịch họp ngày mai');
    expect(find.byType(IntentExamplesSheet), findsNothing);
  });
}
