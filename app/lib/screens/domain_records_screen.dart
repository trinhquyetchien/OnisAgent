import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:intl/intl.dart';

import '../services/api_service.dart';
import '../services/app_data_service.dart';

enum DomainFieldType { text, amount, date, choice }

class DomainRecordField {
  const DomainRecordField({
    required this.key,
    required this.label,
    this.type = DomainFieldType.text,
    this.choices = const [],
    this.required = false,
  });

  final String key;
  final String label;
  final DomainFieldType type;
  final List<String> choices;
  final bool required;
}

class DomainRecordsScreen extends StatefulWidget {
  const DomainRecordsScreen({
    required this.collection,
    required this.title,
    required this.fields,
    required this.primaryField,
    super.key,
  });

  final String collection;
  final String title;
  final List<DomainRecordField> fields;
  final String primaryField;

  @override
  State<DomainRecordsScreen> createState() => _DomainRecordsScreenState();
}

class _DomainRecordsScreenState extends State<DomainRecordsScreen> {
  final ApiService _api = ApiService();
  List<Map<String, dynamic>> _records = [];
  bool _loading = true;
  String? _error;
  String _debtFilter = 'all';

  bool _matchesFilter(Map<String, dynamic> record) =>
      widget.collection != 'debts' ||
      _debtFilter == 'all' ||
      record['debt_type'] == _debtFilter;

  String _displayValue(String key, dynamic value) {
    final raw = value?.toString() ?? '';
    if (key == 'debt_type') {
      return switch (raw) {
        'borrow' => 'Tôi vay người này',
        'lend' => 'Người này vay tôi',
        _ => raw,
      };
    }
    if (key == 'status') {
      return switch (raw) {
        'open' => 'Còn nợ',
        'partial' => 'Đã trả một phần',
        'repaid' => 'Đã trả hết',
        _ => raw,
      };
    }
    return _formatValue(key, value);
  }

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
      final records = await _api.listDomainRecords(widget.collection);
      if (!mounted) return;
      setState(() {
        _records = records.whereType<Map<String, dynamic>>().toList(
          growable: false,
        );
      });
    } on Exception catch (error) {
      if (mounted) setState(() => _error = error.toString());
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _editRecord([Map<String, dynamic>? record]) async {
    final controllers = {
      for (final field in widget.fields)
        if (field.type != DomainFieldType.choice)
          field.key: TextEditingController(
            text: record?[field.key]?.toString() ?? '',
          ),
    };
    final choices = {
      for (final field in widget.fields)
        if (field.type == DomainFieldType.choice)
          field.key:
              record?[field.key]?.toString() ??
              (field.choices.isEmpty ? '' : field.choices.first),
    };
    String? validationError;
    var saving = false;

    final saved = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => StatefulBuilder(
        builder: (context, setDialogState) => AlertDialog(
          title: Text(
            record == null ? 'Thêm ${widget.title}' : 'Sửa ${widget.title}',
          ),
          content: SizedBox(
            width: 460,
            child: SingleChildScrollView(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  for (final field in widget.fields)
                    Padding(
                      padding: const EdgeInsets.only(bottom: 12),
                      child: _buildField(
                        field,
                        controllers[field.key],
                        choices[field.key],
                        (value) =>
                            setDialogState(() => choices[field.key] = value),
                      ),
                    ),
                  if (validationError != null)
                    Align(
                      alignment: Alignment.centerLeft,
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
                      final values = <String, dynamic>{};
                      for (final field in widget.fields) {
                        final value = field.type == DomainFieldType.choice
                            ? choices[field.key]
                            : controllers[field.key]!.text.trim();
                        if (field.required &&
                            (value == null || value.isEmpty)) {
                          setDialogState(
                            () => validationError =
                                'Vui lòng nhập ${field.label.toLowerCase()}.',
                          );
                          return;
                        }
                        if (value == null || value.isEmpty) continue;
                        if (field.type == DomainFieldType.date &&
                            DateTime.tryParse(value) == null) {
                          setDialogState(
                            () => validationError =
                                '${field.label} phải có định dạng YYYY-MM-DD.',
                          );
                          return;
                        }
                        if (field.type == DomainFieldType.amount) {
                          final parsed = double.tryParse(
                            value.replaceAll(',', '').replaceAll(' ', ''),
                          );
                          if (parsed == null ||
                              !parsed.isFinite ||
                              parsed < 0) {
                            setDialogState(
                              () => validationError =
                                  '${field.label} phải là số hợp lệ.',
                            );
                            return;
                          }
                          values[field.key] = parsed;
                        } else if (field.type == DomainFieldType.choice &&
                            (value == 'true' || value == 'false')) {
                          values[field.key] = value == 'true';
                        } else {
                          values[field.key] = value;
                        }
                      }

                      setDialogState(() {
                        saving = true;
                        validationError = null;
                      });
                      try {
                        if (record == null) {
                          await _api.createDomainRecord(
                            widget.collection,
                            values,
                          );
                        } else {
                          await _api.updateDomainRecord(
                            widget.collection,
                            record['id'].toString(),
                            values,
                          );
                        }
                        if (dialogContext.mounted) {
                          Navigator.pop(dialogContext, true);
                        }
                      } on Exception catch (error) {
                        if (dialogContext.mounted) {
                          setDialogState(
                            () => validationError = error.toString(),
                          );
                        }
                      } finally {
                        if (dialogContext.mounted) {
                          setDialogState(() => saving = false);
                        }
                      }
                    },
              child: const Text('Lưu'),
            ),
          ],
        ),
      ),
    );
    for (final controller in controllers.values) {
      controller.dispose();
    }
    if (saved == true) {
      await _load();
      await AppDataService().refresh();
    }
  }

  Widget _buildField(
    DomainRecordField field,
    TextEditingController? controller,
    String? selectedChoice,
    ValueChanged<String> onChoiceChanged,
  ) {
    if (field.type == DomainFieldType.choice) {
      return DropdownButtonFormField<String>(
        initialValue: field.choices.contains(selectedChoice)
            ? selectedChoice
            : field.choices.first,
        decoration: InputDecoration(labelText: field.label),
        items: [
          for (final choice in field.choices)
            DropdownMenuItem(
              value: choice,
              child: Text(_displayValue(field.key, choice)),
            ),
        ],
        onChanged: (value) {
          if (value != null) onChoiceChanged(value);
        },
      );
    }

    return TextField(
      controller: controller,
      keyboardType: field.type == DomainFieldType.amount
          ? const TextInputType.numberWithOptions(decimal: true)
          : TextInputType.text,
      inputFormatters: field.type == DomainFieldType.amount
          ? [FilteringTextInputFormatter.allow(RegExp(r'[\d., ]'))]
          : null,
      decoration: InputDecoration(
        labelText: field.label,
        hintText: switch (field.type) {
          DomainFieldType.date => 'YYYY-MM-DD',
          DomainFieldType.amount => 'Ví dụ: 500000',
          _ => null,
        },
      ),
    );
  }

  Future<void> _deleteRecord(Map<String, dynamic> record) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Xóa dữ liệu?'),
        content: Text(
          'Bạn có chắc muốn xóa “${record[widget.primaryField] ?? widget.title}”?',
        ),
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
      await _api.deleteDomainRecord(widget.collection, record['id'].toString());
      await _load();
      await AppDataService().refresh();
    } on Exception catch (error) {
      if (mounted) setState(() => _error = error.toString());
    }
  }

  String _formatValue(String value, dynamic raw) {
    if (raw == null || raw.toString().isEmpty) return '';
    if (value.contains('amount') ||
        value == 'budget' ||
        value == 'target_amount' ||
        value == 'current_amount') {
      final number = double.tryParse(raw.toString());
      if (number != null) {
        return NumberFormat.currency(
          locale: 'vi_VN',
          symbol: '₫',
          decimalDigits: 0,
        ).format(number);
      }
    }
    return raw.toString();
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(20, 16, 20, 12),
          child: Row(
            children: [
              Expanded(
                child: Text(
                  widget.title,
                  style: theme.textTheme.titleLarge?.copyWith(
                    fontWeight: FontWeight.bold,
                  ),
                ),
              ),
              IconButton(
                tooltip: 'Tải lại',
                onPressed: _loading ? null : _load,
                icon: const Icon(Icons.refresh_rounded),
              ),
              FilledButton.icon(
                onPressed: () => _editRecord(),
                icon: const Icon(Icons.add_rounded),
                label: const Text('Thêm'),
              ),
            ],
          ),
        ),
        if (widget.collection == 'debts')
          Padding(
            padding: const EdgeInsets.fromLTRB(20, 0, 20, 12),
            child: SegmentedButton<String>(
              segments: const [
                ButtonSegment(value: 'all', label: Text('Tất cả')),
                ButtonSegment(value: 'borrow', label: Text('Tôi vay')),
                ButtonSegment(value: 'lend', label: Text('Cho vay')),
              ],
              selected: {_debtFilter},
              onSelectionChanged: (selected) =>
                  setState(() => _debtFilter = selected.first),
            ),
          ),
        if (_error != null)
          MaterialBanner(
            content: Text(_error!),
            actions: [
              TextButton(onPressed: _load, child: const Text('Thử lại')),
            ],
          ),
        Expanded(
          child: _loading
              ? const Center(child: CircularProgressIndicator())
              : _records.isEmpty
              ? Center(
                  child: Text(
                    'Chưa có ${widget.title.toLowerCase()} nào được lưu.',
                    style: theme.textTheme.bodyMedium,
                  ),
                )
              : _records.where(_matchesFilter).isEmpty
              ? Center(
                  child: Text(
                    'Chưa có khoản nợ nào trong mục này.',
                    style: theme.textTheme.bodyMedium,
                  ),
                )
              : ListView.separated(
                  padding: const EdgeInsets.fromLTRB(20, 4, 20, 20),
                  itemCount: _records.where(_matchesFilter).length,
                  separatorBuilder: (_, _) => const SizedBox(height: 8),
                  itemBuilder: (context, index) {
                    final record = _records
                        .where(_matchesFilter)
                        .elementAt(index);
                    final title =
                        record[widget.primaryField]?.toString() ??
                        record['person']?.toString() ??
                        widget.title;
                    final details = widget.fields
                        .where((field) => field.key != widget.primaryField)
                        .map((field) {
                          final value = _displayValue(
                            field.key,
                            record[field.key],
                          );
                          return value.isEmpty
                              ? null
                              : '${field.label}: $value';
                        })
                        .whereType<String>()
                        .join(' • ');
                    final isDebt = widget.collection == 'debts';
                    final debtType = record['debt_type']?.toString();
                    final debtStatus = record['status']?.toString();
                    final statusColor = debtStatus == 'repaid'
                        ? Colors.green
                        : debtStatus == 'partial'
                        ? Colors.orange
                        : theme.colorScheme.error;
                    return Card(
                      child: ListTile(
                        title: Text(
                          isDebt
                              ? '${debtType == 'borrow' ? 'Tôi vay' : 'Cho vay'} • $title'
                              : title,
                        ),
                        subtitle: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            if (isDebt)
                              Padding(
                                padding: const EdgeInsets.only(top: 6),
                                child: Chip(
                                  visualDensity: VisualDensity.compact,
                                  label: Text(
                                    _displayValue('status', debtStatus),
                                  ),
                                  backgroundColor: statusColor.withValues(
                                    alpha: 0.12,
                                  ),
                                  side: BorderSide.none,
                                  labelStyle: TextStyle(color: statusColor),
                                ),
                              ),
                            if (details.isNotEmpty) Text(details),
                            if (isDebt && record['remaining_amount'] != null)
                              Text(
                                'Còn lại: ${_formatValue('amount', record['remaining_amount'])}',
                              ),
                          ],
                        ),
                        trailing: PopupMenuButton<String>(
                          onSelected: (action) {
                            if (action == 'edit') _editRecord(record);
                            if (action == 'delete') _deleteRecord(record);
                          },
                          itemBuilder: (_) => const [
                            PopupMenuItem(value: 'edit', child: Text('Sửa')),
                            PopupMenuItem(value: 'delete', child: Text('Xóa')),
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
}
