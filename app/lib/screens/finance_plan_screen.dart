import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import '../services/api_service.dart';
import '../services/app_data_service.dart';
import 'domain_records_screen.dart';

class FinancePlanScreen extends StatefulWidget {
  const FinancePlanScreen({super.key});

  @override
  State<FinancePlanScreen> createState() => _FinancePlanScreenState();
}

class _FinancePlanScreenState extends State<FinancePlanScreen> {
  final _api = ApiService();
  bool _loading = false;
  String? _suggestion;
  String? _error;

  Future<void> _requestSuggestion() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      await AppDataService().refresh();
      final response = await _api.sendMessage(
        text: 'Với số dư còn lại hãy lên kế hoạch chi tiêu tháng này',
      );
      if (!mounted) return;
      setState(() => _suggestion = response.reply);
    } on Exception catch (error) {
      if (mounted) setState(() => _error = error.toString());
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final money = NumberFormat.currency(
      locale: 'vi_VN',
      symbol: '₫',
      decimalDigits: 0,
    );
    return Column(
      children: [
        ListenableBuilder(
          listenable: AppDataService(),
          builder: (context, _) => Padding(
            padding: const EdgeInsets.fromLTRB(20, 16, 20, 0),
            child: Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Số dư đã ghi', style: theme.textTheme.labelLarge),
                    const SizedBox(height: 4),
                    Text(
                      money.format(AppDataService().balance),
                      style: theme.textTheme.headlineSmall,
                    ),
                    const SizedBox(height: 12),
                    FilledButton.icon(
                      onPressed: _loading ? null : _requestSuggestion,
                      icon: const Icon(Icons.auto_awesome_outlined),
                      label: Text(
                        _loading ? 'Đang lập kế hoạch...' : 'AI gợi ý kế hoạch',
                      ),
                    ),
                    if (_error != null) ...[
                      const SizedBox(height: 8),
                      Text(
                        _error!,
                        style: TextStyle(color: theme.colorScheme.error),
                      ),
                    ],
                    if (_suggestion != null) ...[
                      const SizedBox(height: 12),
                      Text(_suggestion!),
                      const SizedBox(height: 8),
                      const Text(
                        'Bạn có thể thêm hoặc sửa từng khoản trong danh sách bên dưới.',
                      ),
                    ],
                  ],
                ),
              ),
            ),
          ),
        ),
        const Expanded(
          child: DomainRecordsScreen(
            collection: 'plans',
            title: 'Kế hoạch chi tiêu',
            primaryField: 'title',
            fields: [
              DomainRecordField(
                key: 'title',
                label: 'Tên khoản',
                required: true,
              ),
              DomainRecordField(key: 'category', label: 'Danh mục'),
              DomainRecordField(
                key: 'budget',
                label: 'Số tiền dự kiến (đ)',
                type: DomainFieldType.amount,
                required: true,
              ),
              DomainRecordField(key: 'period', label: 'Kỳ kế hoạch'),
              DomainRecordField(
                key: 'status',
                label: 'Trạng thái',
                type: DomainFieldType.choice,
                choices: ['draft', 'active', 'completed'],
              ),
            ],
          ),
        ),
      ],
    );
  }
}
