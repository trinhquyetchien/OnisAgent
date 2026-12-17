import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:intl/intl.dart';

import '../services/api_service.dart';
import '../services/app_data_service.dart';

/// Records linked to a goal or debt through the atomic backend operations.
class LedgerActivityScreen extends StatefulWidget {
  const LedgerActivityScreen({required this.savings, super.key});

  final bool savings;

  @override
  State<LedgerActivityScreen> createState() => _LedgerActivityScreenState();
}

class _LedgerActivityScreenState extends State<LedgerActivityScreen> {
  final ApiService _api = ApiService();
  final _money = NumberFormat.currency(
    locale: 'vi_VN',
    symbol: '₫',
    decimalDigits: 0,
  );
  List<Map<String, dynamic>> _parents = [];
  List<Map<String, dynamic>> _records = [];
  bool _loading = true;
  String? _error;

  String get _parentCollection => widget.savings ? 'savings_goals' : 'debts';
  String get _recordCollection =>
      widget.savings ? 'savings_contributions' : 'debt_repayments';

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final parents = await _api.listDomainRecords(_parentCollection);
      final records = await _api.listDomainRecords(_recordCollection);
      if (!mounted) return;
      setState(() {
        _parents = parents
            .whereType<Map<String, dynamic>>()
            .where(
              (item) =>
                  widget.savings ||
                  (item['status'] != 'repaid' &&
                      (double.tryParse(item['amount']?.toString() ?? '') ?? 0) >
                          0),
            )
            .toList();
        _records = records
            .whereType<Map<String, dynamic>>()
            .toList()
            .reversed
            .toList();
      });
      await AppDataService().refresh();
    } on Exception catch (error) {
      if (mounted) setState(() => _error = error.toString());
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _add() async {
    if (_parents.isEmpty) return;
    final amount = TextEditingController();
    var selectedId = _parents.first['id'].toString();
    var withdrawing = false;
    var saving = false;
    String? validationError;
    final saved = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => StatefulBuilder(
        builder: (context, updateDialog) => AlertDialog(
          title: Text(widget.savings ? 'Góp hoặc rút quỹ' : 'Ghi nhận trả nợ'),
          content: SizedBox(
            width: 420,
            child: SingleChildScrollView(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  DropdownButtonFormField<String>(
                    initialValue: selectedId,
                    decoration: InputDecoration(
                      labelText: widget.savings ? 'Mục tiêu' : 'Khoản nợ',
                    ),
                    items: _parents
                        .map(
                          (parent) => DropdownMenuItem(
                            value: parent['id'].toString(),
                            child: Text(
                              widget.savings
                                  ? (parent['title'] ??
                                            parent['goal_name'] ??
                                            'Mục tiêu')
                                        .toString()
                                  : (parent['person'] ?? 'Khoản nợ').toString(),
                              overflow: TextOverflow.ellipsis,
                            ),
                          ),
                        )
                        .toList(),
                    onChanged: saving
                        ? null
                        : (value) {
                            if (value != null) {
                              updateDialog(() => selectedId = value);
                            }
                          },
                  ),
                  const SizedBox(height: 12),
                  TextField(
                    controller: amount,
                    keyboardType: const TextInputType.numberWithOptions(
                      decimal: true,
                    ),
                    inputFormatters: [
                      FilteringTextInputFormatter.allow(RegExp(r'[\d.]')),
                    ],
                    decoration: const InputDecoration(labelText: 'Số tiền (đ)'),
                  ),
                  if (widget.savings) ...[
                    const SizedBox(height: 12),
                    SegmentedButton<bool>(
                      segments: const [
                        ButtonSegment(value: false, label: Text('Góp quỹ')),
                        ButtonSegment(value: true, label: Text('Rút quỹ')),
                      ],
                      selected: {withdrawing},
                      onSelectionChanged: saving
                          ? null
                          : (values) =>
                                updateDialog(() => withdrawing = values.first),
                    ),
                  ],
                  if (validationError != null)
                    Padding(
                      padding: const EdgeInsets.only(top: 12),
                      child: Text(
                        validationError!,
                        style: TextStyle(
                          color: Theme.of(context).colorScheme.error,
                        ),
                      ),
                    ),
                ],
              ),
            ),
          ),
          actions: [
            TextButton(
              onPressed: saving
                  ? null
                  : () => Navigator.pop(dialogContext, false),
              child: const Text('Hủy'),
            ),
            FilledButton(
              onPressed: saving
                  ? null
                  : () async {
                      final value = double.tryParse(amount.text.trim());
                      if (value == null || !value.isFinite || value <= 0) {
                        updateDialog(
                          () => validationError = 'Nhập số tiền lớn hơn 0.',
                        );
                        return;
                      }
                      updateDialog(() {
                        saving = true;
                        validationError = null;
                      });
                      try {
                        if (widget.savings) {
                          await _api.recordSavingsContribution(
                            selectedId,
                            withdrawing
                                ? '-${amount.text.trim()}'
                                : amount.text.trim(),
                          );
                        } else {
                          await _api.recordDebtRepayment(
                            selectedId,
                            amount.text.trim(),
                          );
                        }
                        if (dialogContext.mounted) {
                          Navigator.pop(dialogContext, true);
                        }
                      } on Exception catch (error) {
                        if (dialogContext.mounted) {
                          updateDialog(
                            () => validationError = error.toString(),
                          );
                        }
                      } finally {
                        if (dialogContext.mounted) {
                          updateDialog(() => saving = false);
                        }
                      }
                    },
              child: const Text('Lưu'),
            ),
          ],
        ),
      ),
    );
    amount.dispose();
    if (saved == true && mounted) await _load();
  }

  Future<void> _delete(Map<String, dynamic> record) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Xóa bản ghi?'),
        content: const Text('Số dư liên kết sẽ được điều chỉnh lại.'),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Hủy'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Xóa'),
          ),
        ],
      ),
    );
    if (confirmed != true) return;
    try {
      await _api.deleteDomainRecord(_recordCollection, record['id'].toString());
      await _load();
    } on Exception catch (error) {
      if (mounted) setState(() => _error = error.toString());
    }
  }

  @override
  Widget build(BuildContext context) => Column(
    children: [
      Padding(
        padding: const EdgeInsets.fromLTRB(20, 16, 20, 12),
        child: Row(
          children: [
            Expanded(
              child: Text(
                widget.savings ? 'Lịch sử góp quỹ' : 'Lịch sử trả nợ',
                style: Theme.of(
                  context,
                ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.bold),
              ),
            ),
            IconButton(
              tooltip: 'Tải lại',
              onPressed: _loading ? null : _load,
              icon: const Icon(Icons.refresh_rounded),
            ),
            FilledButton.icon(
              onPressed: _loading || _parents.isEmpty ? null : _add,
              icon: const Icon(Icons.add_rounded),
              label: Text(widget.savings ? 'Góp / rút' : 'Ghi trả nợ'),
            ),
          ],
        ),
      ),
      if (_error != null)
        MaterialBanner(
          content: Text(_error!),
          actions: [TextButton(onPressed: _load, child: const Text('Thử lại'))],
        ),
      Expanded(
        child: _loading
            ? const Center(child: CircularProgressIndicator())
            : _records.isEmpty
            ? Center(
                child: Text(
                  _parents.isEmpty
                      ? 'Hãy tạo ${widget.savings ? 'mục tiêu tiết kiệm' : 'khoản nợ'} trước.'
                      : 'Chưa có bản ghi nào.',
                ),
              )
            : ListView.separated(
                padding: const EdgeInsets.fromLTRB(20, 4, 20, 20),
                itemCount: _records.length,
                separatorBuilder: (_, _) => const SizedBox(height: 8),
                itemBuilder: (context, index) {
                  final record = _records[index];
                  final amount =
                      double.tryParse(record['amount']?.toString() ?? '') ?? 0;
                  return Card(
                    child: ListTile(
                      leading: Icon(
                        widget.savings
                            ? Icons.savings_outlined
                            : Icons.receipt_long_outlined,
                      ),
                      title: Text(
                        (record[widget.savings ? 'goal_name' : 'person'] ??
                                'Bản ghi')
                            .toString(),
                      ),
                      subtitle: Text(
                        record['created_at']?.toString().split('T').first ?? '',
                      ),
                      trailing: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Text(
                            _money.format(amount),
                            style: const TextStyle(fontWeight: FontWeight.bold),
                          ),
                          IconButton(
                            tooltip: 'Xóa bản ghi',
                            onPressed: () => _delete(record),
                            icon: const Icon(Icons.delete_outline_rounded),
                          ),
                        ],
                      ),
                    ),
                  );
                },
              ),
      ),
    ],
  );
}
