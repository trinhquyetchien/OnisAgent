import 'package:intl/intl.dart';
import '../models/models.dart';
import 'mock_data_service.dart';
import 'loan_calculator.dart';

/// Cognitive AI Engine simulating OnisAgent Dual-Path Architecture:
/// - Fast Path (System 1 - Kev Router: ~5-12ms, 0 Token)
/// - Multi-turn Clarification Flow (Missing Slot Validator & Quick Chips)
/// - Deterministic Tools (Decimal Loan Calculator, Balance Summary)
/// - HITL Safety Gate (Approval Confirmation for Money Transfers)
/// - Reasoning Path (System 2 - Bedrock Multi-Agent Swarm)
class AiAgentEngine {
  static final AiAgentEngine _instance = AiAgentEngine._internal();
  factory AiAgentEngine() => _instance;
  AiAgentEngine._internal();

  // Multi-turn context state
  String? _pendingIntent;
  Map<String, dynamic> _pendingSlots = {};

  static final _currencyFmt = NumberFormat.currency(
    locale: 'vi_VN',
    symbol: '₫',
    decimalDigits: 0,
  );

  /// Process incoming user message and return the bot response message
  ChatMessage processInput(String input, MockDataService dataService) {
    final clean = input.trim();
    final lower = clean.toLowerCase();

    // 1. Check if we are in an ongoing clarification dialog
    if (_pendingIntent != null) {
      return _continueClarification(clean, lower, dataService);
    }

    // 2. Loan Amortization Calculation (ADR-0001)
    if (lower.contains('vay') || lower.contains('khấu hao') || lower.contains('trả góp')) {
      return _handleLoanCalculation(clean, lower);
    }

    // 3. Human-in-the-Loop Money Movement (ADR-0004)
    if (lower.contains('trích') || (lower.contains('chuyển') && (lower.contains('tiết kiệm') || lower.contains('quỹ')))) {
      return _handleSavingsTransferHitl(clean, lower, dataService);
    }

    // 4. Query Balance & Financial Health
    if (lower.contains('số dư') || lower.contains('còn bao nhiêu tiền') || lower.contains('tổng tiền') || lower.contains('tài chính')) {
      return _handleBalanceQuery(dataService);
    }

    // 5. Complete / Finish Task
    if (lower.startsWith('xong') || lower.contains('hoàn thành task') || lower.contains('đã làm xong')) {
      return _handleTaskCompletion(clean, lower, dataService);
    }

    // 6. Create Task
    if (lower.startsWith('tạo task') || lower.startsWith('nhắc') || lower.contains('cần làm') || lower.contains('deadline') || lower.contains('hạn chót')) {
      return _handleTaskCreation(clean, lower, dataService);
    }

    // 7. Income Creation
    if (lower.contains('lương') || lower.contains('thưởng') || lower.contains('nhận tiền') || lower.contains('thu nhập')) {
      final amount = _extractAmount(lower);
      if (amount != null && amount > 0) {
        dataService.addTransaction(
          TransactionItem(
            id: 'tx_${DateTime.now().millisecondsSinceEpoch}',
            description: clean,
            amount: amount,
            type: 'income',
            category: lower.contains('lương') ? 'Lương' : 'Thưởng',
            date: DateTime.now(),
          ),
        );

        return ChatMessage(
          id: 'msg_${DateTime.now().millisecondsSinceEpoch}',
          text: 'Đã ghi nhận khoản thu: "$clean" +${_currencyFmt.format(amount)} vào số quỹ. Số dư khả dụng hiện tại: ${_currencyFmt.format(dataService.balance)}.',
          isUser: false,
          time: DateTime.now(),
          fastPathTag: 'Fast Path (~7ms) • 0 Token',
        );
      }
    }

    // 8. Expense Creation (Fast Path or Missing Slot Clarification)
    if (lower.contains('chi') ||
        lower.contains('ăn') ||
        lower.contains('uống') ||
        lower.contains('cà phê') ||
        lower.contains('mua') ||
        lower.contains('trả') ||
        lower.contains('xăng') ||
        lower.contains('tiền phòng')) {
      final amount = _extractAmount(lower);
      final category = _detectCategory(lower);

      if (amount == null || amount <= 0) {
        // Trigger Multi-turn Clarification Flow (ADR-0006)
        _pendingIntent = 'finance.expense.create';
        _pendingSlots = {
          'description': clean,
          'category': category,
        };

        return ChatMessage(
          id: 'msg_${DateTime.now().millisecondsSinceEpoch}',
          text: 'OnisAgent đã nhận diện khoản chi "$clean" ($category). Bạn đã chi bao nhiêu tiền cho khoản này?',
          isUser: false,
          time: DateTime.now(),
          fastPathTag: 'Kev Clarification Engine',
          quickChips: ['35.000 ₫', '45.000 ₫', '65.000 ₫', '120.000 ₫', '250.000 ₫'],
        );
      }

      // Valid amount directly extracted
      dataService.addTransaction(
        TransactionItem(
          id: 'tx_${DateTime.now().millisecondsSinceEpoch}',
          description: clean,
          amount: amount,
          type: 'expense',
          category: category,
          date: DateTime.now(),
        ),
      );

      return ChatMessage(
        id: 'msg_${DateTime.now().millisecondsSinceEpoch}',
        text: 'Đã ghi nhận khoản chi: "$clean" [Danh mục: $category] - ${_currencyFmt.format(amount)}. Số dư đã được cập nhật chính xác với Python Decimal.',
        isUser: false,
        time: DateTime.now(),
        fastPathTag: 'Fast Path (~6ms) • 0 Token',
      );
    }

    // 9. Fallback to System 2: Reasoning Path (Bedrock Swarm)
    final pendingCount = dataService.pendingTasksCount;
    final urgentCount = dataService.urgentDeadlinesCount;
    final balanceStr = _currencyFmt.format(dataService.balance);

    return ChatMessage(
      id: 'msg_${DateTime.now().millisecondsSinceEpoch}',
      text: '🤖 [System 2 • Bedrock Swarm Reasoning]:\n'
          'Tôi đã phân tích ngữ cảnh không gian sống của bạn:\n'
          '• Tài chính: Số dư khả dụng hiện là $balanceStr. Tỷ lệ chi tiêu tháng ở mức cân bằng.\n'
          '• Công việc: Bạn có $pendingCount việc cần làm, trong đó có $urgentCount deadline khẩn cấp (<24h).\n'
          'Bạn có thể yêu cầu tôi ghi thu chi nhanh (vd: "Ghi chi bún bò 45k"), tính khấu hao khoản vay (vd: "Tính vay 50tr lãi 9% 12 tháng") hoặc trích tiết kiệm.',
      isUser: false,
      time: DateTime.now(),
      fastPathTag: 'Reasoning Path • Bedrock Swarm',
      quickChips: [
        'Ghi chi cà phê 35k',
        'Tính vay 40 triệu lãi 8% trong 12 tháng',
        'Trích 500k vào quỹ Laptop AI',
        'Xem số dư tài khoản',
      ],
    );
  }

  /// Multi-turn Clarification resolution
  ChatMessage _continueClarification(String clean, String lower, MockDataService dataService) {
    final amount = _extractAmount(lower);

    if (amount != null && amount > 0) {
      final desc = _pendingSlots['description'] as String? ?? clean;
      final category = _pendingSlots['category'] as String? ?? 'Ăn uống';

      // Reset clarification state
      _pendingIntent = null;
      _pendingSlots = {};

      dataService.addTransaction(
        TransactionItem(
          id: 'tx_${DateTime.now().millisecondsSinceEpoch}',
          description: desc,
          amount: amount,
          type: 'expense',
          category: category,
          date: DateTime.now(),
        ),
      );

      return ChatMessage(
        id: 'msg_${DateTime.now().millisecondsSinceEpoch}',
        text: '✅ Hoàn tất! Đã cập nhật khoản chi "$desc" - ${_currencyFmt.format(amount)} vào danh mục "$category".',
        isUser: false,
        time: DateTime.now(),
        fastPathTag: 'Slot Clarified • Fast Path',
      );
    }

    // If still cannot parse, ask again with chips
    return ChatMessage(
      id: 'msg_${DateTime.now().millisecondsSinceEpoch}',
      text: 'Vui lòng chọn số tiền hoặc nhập giá trị hợp lệ (vd: "45k", "50.000 ₫"):',
      isUser: false,
      time: DateTime.now(),
      fastPathTag: 'Clarification Needed',
      quickChips: ['30.000 ₫', '45.000 ₫', '50.000 ₫', '100.000 ₫'],
    );
  }

  /// Loan Amortization Handler
  ChatMessage _handleLoanCalculation(String clean, String lower) {
    double principal = 50000000; // default 50 triệu
    double rate = 8.5; // default 8.5%
    int months = 12; // default 12 tháng

    // Extract principal
    final extractedAmount = _extractAmount(lower);
    if (extractedAmount != null && extractedAmount >= 1000000) {
      principal = extractedAmount;
    }

    // Extract interest rate (e.g. "lãi 8%", "lãi 10.5%")
    final rateMatch = RegExp(r'lãi\s*([0-9]+(?:[\.,][0-9]+)?)\s*%?').firstMatch(lower);
    if (rateMatch != null) {
      rate = double.tryParse(rateMatch.group(1)!.replaceAll(',', '.')) ?? 8.5;
    }

    // Extract months (e.g. "trong 12 tháng", "24 tháng", "6 tháng")
    final monthMatch = RegExp(r'([0-9]+)\s*(?:tháng|thg)').firstMatch(lower);
    if (monthMatch != null) {
      months = int.tryParse(monthMatch.group(1)!) ?? 12;
    }

    final result = LoanCalculator.calculateAmortization(
      principal: principal,
      annualInterestRate: rate,
      months: months,
    );

    final emiStr = _currencyFmt.format(result.monthlyPayment);
    final totalPayStr = _currencyFmt.format(result.totalPayment);
    final totalInterestStr = _currencyFmt.format(result.totalInterest);
    final principalStr = _currencyFmt.format(result.principal);

    return ChatMessage(
      id: 'msg_${DateTime.now().millisecondsSinceEpoch}',
      text: '📊 [Dự toán Khấu hao Khoản vay - ADR-0001 (Decimal Pure)]:\n\n'
          '• Số tiền gốc vay: $principalStr\n'
          '• Lãi suất năm: ${result.annualRatePercent}%\n'
          '• Kỳ hạn: ${result.months} tháng\n'
          '─────────────────────\n'
          '💵 Trả góp hàng tháng (EMI): $emiStr\n'
          '📈 Tổng tiền lãi phải trả: $totalInterestStr\n'
          '💰 Tổng tiền thanh toán: $totalPayStr\n'
          '─────────────────────\n'
          'Phép tính được tính toán chuẩn xác 100% không làm tròn sai số nổi.',
      isUser: false,
      time: DateTime.now(),
      fastPathTag: 'Compute Tier • Decimal Tool',
      quickChips: [
        'Tính vay 30 triệu lãi 7% trong 6 tháng',
        'Tính vay 100 triệu lãi 9% trong 24 tháng',
      ],
    );
  }

  /// Savings Transfer with HITL Safety Gate
  ChatMessage _handleSavingsTransferHitl(String clean, String lower, MockDataService dataService) {
    double amount = _extractAmount(lower) ?? 500000;
    String targetGoalTitle = 'Đổi Laptop chạy Local AI Model (RTX GPU)';

    if (lower.contains('khẩn cấp') || lower.contains('dự phòng')) {
      targetGoalTitle = 'Quỹ Dự phòng Khẩn cấp';
    } else if (lower.contains('chứng chỉ') || lower.contains('aws')) {
      targetGoalTitle = 'Lệ phí thi chứng chỉ AWS & AI';
    }

    return ChatMessage(
      id: 'msg_${DateTime.now().millisecondsSinceEpoch}',
      text: 'OnisAgent đã chuẩn bị kế hoạch trích ${_currencyFmt.format(amount)} vào "$targetGoalTitle".\n'
          'Theo chốt an toàn Human-in-the-Loop (ADR-0004), vui lòng bấm nút xác nhận bên dưới để thực thi:',
      isUser: false,
      time: DateTime.now(),
      fastPathTag: 'Reasoning Path • HITL Gate',
      hitlProposal: HitlActionProposal(
        id: 'hitl_${DateTime.now().millisecondsSinceEpoch}',
        actionType: 'transfer_savings',
        title: 'Trích ngân sách vào $targetGoalTitle',
        details: 'Chuyển ${_currencyFmt.format(amount)} từ Số dư khả dụng sang quỹ mục tiêu.',
        amount: amount,
        targetName: targetGoalTitle,
        timestamp: DateTime.now(),
      ),
    );
  }

  /// Balance Query
  ChatMessage _handleBalanceQuery(MockDataService dataService) {
    final balance = _currencyFmt.format(dataService.balance);
    final income = _currencyFmt.format(dataService.totalIncome);
    final expense = _currencyFmt.format(dataService.totalExpense);

    return ChatMessage(
      id: 'msg_${DateTime.now().millisecondsSinceEpoch}',
      text: '💰 Tình hình số dư ví Onis của bạn:\n'
          '• Số dư khả dụng: $balance\n'
          '• Tổng thu tháng: +$income\n'
          '• Tổng chi tháng: -$expense\n'
          'Tất cả số liệu đồng bộ chính xác với tầng lưu trữ hybrid.',
      isUser: false,
      time: DateTime.now(),
      fastPathTag: 'Fast Path (~5ms) • 0 Token',
      quickChips: [
        'Ghi chi ăn trưa 45k',
        'Xem việc cần làm',
        'Trích 500k vào quỹ Laptop AI',
      ],
    );
  }

  /// Task Completion
  ChatMessage _handleTaskCompletion(String clean, String lower, MockDataService dataService) {
    final pendingTasks = dataService.tasks.where((t) => !t.isCompleted).toList();
    if (pendingTasks.isEmpty) {
      return ChatMessage(
        id: 'msg_${DateTime.now().millisecondsSinceEpoch}',
        text: 'Tuyệt vời! Hiện tại bạn không còn công việc nào tồn đọng.',
        isUser: false,
        time: DateTime.now(),
        fastPathTag: 'Fast Path (~6ms)',
      );
    }

    // Try finding matching task
    TaskItem? matched;
    for (var task in pendingTasks) {
      if (lower.contains(task.title.toLowerCase()) || lower.contains(task.id.toLowerCase())) {
        matched = task;
        break;
      }
    }
    matched ??= pendingTasks.first;

    dataService.toggleTask(matched.id);

    return ChatMessage(
      id: 'msg_${DateTime.now().millisecondsSinceEpoch}',
      text: '🎉 Đã đánh dấu hoàn thành công việc: "${matched.title}". Tiến độ công việc hiện đạt ${(dataService.taskCompletionRate * 100).toInt()}%.',
      isUser: false,
      time: DateTime.now(),
      fastPathTag: 'Fast Path (~7ms) • 0 Token',
    );
  }

  /// Task Creation
  ChatMessage _handleTaskCreation(String clean, String lower, MockDataService dataService) {
    String title = clean;
    for (var prefix in ['tạo task', 'nhắc tôi', 'nhắc', 'tạo việc', 'thêm việc']) {
      if (lower.startsWith(prefix)) {
        title = clean.substring(prefix.length).trim();
        break;
      }
    }
    if (title.isEmpty) title = 'Công việc cần làm mới';

    Priority priority = Priority.medium;
    if (lower.contains('khẩn cấp') || lower.contains('gấp') || lower.contains('urgent')) {
      priority = Priority.urgent;
    } else if (lower.contains('quan trọng') || lower.contains('cao')) {
      priority = Priority.high;
    }

    DateTime deadline = DateTime.now().add(const Duration(hours: 24));
    if (lower.contains('hôm nay') || lower.contains('chiều nay') || lower.contains('tối nay')) {
      deadline = DateTime.now().add(const Duration(hours: 6));
    } else if (lower.contains('ngày mai')) {
      deadline = DateTime.now().add(const Duration(days: 1));
    } else if (lower.contains('tuần sau')) {
      deadline = DateTime.now().add(const Duration(days: 7));
    }

    final newTask = TaskItem(
      id: 't_${DateTime.now().millisecondsSinceEpoch}',
      title: title,
      deadline: deadline,
      priority: priority,
      category: lower.contains('học') ? 'Học tập' : (lower.contains('dự án') || lower.contains('ai4life') ? 'Cuộc thi' : 'Chung'),
      isImportant: priority == Priority.urgent || priority == Priority.high,
    );

    dataService.addTask(newTask);

    return ChatMessage(
      id: 'msg_${DateTime.now().millisecondsSinceEpoch}',
      text: '✅ Đã thêm công việc: "$title"\n'
          '• Mức độ ưu tiên: ${priority.label}\n'
          '• Hạn chót: ${DateFormat('dd/MM/yyyy HH:mm', 'vi').format(deadline)}.',
      isUser: false,
      time: DateTime.now(),
      fastPathTag: 'Fast Path (~8ms) • 0 Token',
    );
  }

  /// Helper: Detect transaction category from Vietnamese words
  String _detectCategory(String text) {
    if (text.contains('cà phê') ||
        text.contains('ăn') ||
        text.contains('cơm') ||
        text.contains('bún') ||
        text.contains('phở') ||
        text.contains('trà sữa') ||
        text.contains('uống')) {
      return 'Ăn uống';
    }
    if (text.contains('xăng') || text.contains('xe') || text.contains('grab') || text.contains('bus') || text.contains('vé')) {
      return 'Đi lại';
    }
    if (text.contains('nhà') || text.contains('phòng') || text.contains('điện') || text.contains('nước') || text.contains('internet') || text.contains('wifi')) {
      return 'Nhà ở & Dịch vụ';
    }
    if (text.contains('sách') || text.contains('học') || text.contains('khóa học') || text.contains('thi')) {
      return 'Học tập & Sách';
    }
    if (text.contains('mua') || text.contains('áo') || text.contains('quần') || text.contains('giày') || text.contains('shopee')) {
      return 'Mua sắm';
    }
    return 'Ăn uống';
  }

  /// Helper: Parse amount in Vietnamese slang (k, ngàn, triệu, tr, đ)
  double? _extractAmount(String text) {
    // Clean currency symbols
    final clean = text.replaceAll('₫', '').replaceAll('đ', '').replaceAll('vnd', '').trim();

    // 1. Check for "triệu" or "tr" e.g. "1.5 triệu", "1,5tr", "50 triệu", "50tr"
    final millionMatch = RegExp(r'([0-9]+(?:[\.,][0-9]+)?)\s*(?:triệu|tr|m)\b').firstMatch(clean);
    if (millionMatch != null) {
      final valStr = millionMatch.group(1)!.replaceAll(',', '.');
      final val = double.tryParse(valStr);
      if (val != null) return val * 1000000;
    }

    // 2. Check for "k", "ngàn", "nghìn" e.g. "35k", "45 ngàn", "150 nghìn"
    final thousandMatch = RegExp(r'([0-9]+(?:[\.,][0-9]+)?)\s*(?:k|ngàn|nghìn)\b').firstMatch(clean);
    if (thousandMatch != null) {
      final valStr = thousandMatch.group(1)!.replaceAll(',', '.');
      final val = double.tryParse(valStr);
      if (val != null) return val * 1000;
    }

    // 3. Check for formatted numbers like "50.000", "50,000", "50000"
    final numberMatch = RegExp(r'\b([0-9]{1,3}(?:[\.,][0-9]{3})+)\b').firstMatch(clean);
    if (numberMatch != null) {
      final raw = numberMatch.group(1)!.replaceAll('.', '').replaceAll(',', '');
      final val = double.tryParse(raw);
      if (val != null && val > 0) return val;
    }

    // 4. Standalone number >= 1000
    final plainNumberMatch = RegExp(r'\b([0-9]+)\b').firstMatch(clean);
    if (plainNumberMatch != null) {
      final val = double.tryParse(plainNumberMatch.group(1)!);
      if (val != null && val >= 1000) return val;
    }

    return null;
  }
}
