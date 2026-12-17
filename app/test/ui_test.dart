import 'package:app/main.dart';
import 'package:app/screens/assistant_screen.dart';
import 'package:app/screens/home_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:intl/date_symbol_data_local.dart';

void main() {
  setUpAll(() async => initializeDateFormatting('vi', null));

  Future<void> showShell(WidgetTester tester, Size size) async {
    tester.view.physicalSize = size;
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(const MaterialApp(home: MainNavigationShell()));
    // The shell starts a background API refresh. A bounded pump lets the UI
    // render without waiting for network activity or a persistent indicator.
    await tester.pump(const Duration(milliseconds: 100));
  }

  testWidgets('bottom navigation opens the selected page', (tester) async {
    await showShell(tester, const Size(800, 900));

    expect(find.byType(NavigationBar), findsOneWidget);
    expect(find.byType(NavigationRail), findsNothing);
    expect(find.byType(HomeScreen), findsOneWidget);

    await tester.tap(find.text('Trợ lý AI').last);
    await tester.pump(const Duration(milliseconds: 100));
    expect(find.byType(AssistantScreen), findsOneWidget);
  });

  testWidgets('wide layout uses a navigation rail', (tester) async {
    await showShell(tester, const Size(1200, 900));

    expect(find.byType(NavigationRail), findsOneWidget);
    expect(find.byType(NavigationBar), findsNothing);
    expect(find.byType(HomeScreen), findsOneWidget);
  });
}
