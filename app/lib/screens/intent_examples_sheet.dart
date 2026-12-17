import 'package:flutter/material.dart';

import '../data/intent_examples.dart';

class IntentExamplesSheet extends StatefulWidget {
  const IntentExamplesSheet({required this.onUseExample, super.key});

  final ValueChanged<String> onUseExample;

  @override
  State<IntentExamplesSheet> createState() => _IntentExamplesSheetState();
}

class _IntentExamplesSheetState extends State<IntentExamplesSheet> {
  final TextEditingController _searchController = TextEditingController();
  String _selectedCategory = 'Tất cả';

  static const _categories = [
    'Tất cả',
    'Tài chính',
    'Công việc',
    'Giao thoa',
    'Hệ thống',
  ];

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  List<IntentExample> get _filteredExamples {
    final query = _searchController.text.trim().toLowerCase();
    return intentExamples.where((item) {
      final matchesCategory =
          _selectedCategory == 'Tất cả' || item.category == _selectedCategory;
      final matchesQuery =
          query.isEmpty ||
          item.intent.toLowerCase().contains(query) ||
          item.example.toLowerCase().contains(query);
      return matchesCategory && matchesQuery;
    }).toList();
  }

  String _statusLabel(IntentExampleStatus status) => switch (status) {
    IntentExampleStatus.existing => 'Luồng hiện có',
    IntentExampleStatus.readOnlyOrLimited => 'Tra cứu / giới hạn',
    IntentExampleStatus.implementedReadOnly => 'Có xử lý đọc',
    IntentExampleStatus.notImplemented => 'Chưa thực thi',
  };

  Color _statusColor(IntentExampleStatus status, ColorScheme colors) =>
      switch (status) {
        IntentExampleStatus.existing => colors.primary,
        IntentExampleStatus.readOnlyOrLimited => colors.tertiary,
        IntentExampleStatus.implementedReadOnly => Colors.green.shade700,
        IntentExampleStatus.notImplemented => colors.error,
      };

  void _useExample(String example) {
    widget.onUseExample(example);
    Navigator.of(context).pop();
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colors = theme.colorScheme;
    final items = _filteredExamples;

    return FractionallySizedBox(
      heightFactor: 0.92,
      child: Material(
        color: colors.surface,
        clipBehavior: Clip.antiAlias,
        borderRadius: const BorderRadius.vertical(top: Radius.circular(24)),
        child: SafeArea(
          top: false,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Center(
                child: Container(
                  width: 36,
                  height: 4,
                  margin: const EdgeInsets.only(top: 12, bottom: 14),
                  decoration: BoxDecoration(
                    color: colors.outlineVariant,
                    borderRadius: BorderRadius.circular(4),
                  ),
                ),
              ),
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 20),
                child: Row(
                  children: [
                    Expanded(
                      child: Text(
                        'Khám phá 100 intent',
                        style: theme.textTheme.titleLarge?.copyWith(
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                    ),
                    IconButton(
                      tooltip: 'Đóng',
                      onPressed: () => Navigator.of(context).pop(),
                      icon: const Icon(Icons.close_rounded),
                    ),
                  ],
                ),
              ),
              Padding(
                padding: const EdgeInsets.fromLTRB(20, 4, 20, 10),
                child: Text(
                  'Chọn câu mẫu để đưa vào ô chat. Bạn có thể sửa trước khi gửi.',
                  style: theme.textTheme.bodySmall?.copyWith(
                    color: colors.onSurfaceVariant,
                  ),
                ),
              ),
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 16),
                child: TextField(
                  controller: _searchController,
                  onChanged: (_) => setState(() {}),
                  decoration: InputDecoration(
                    prefixIcon: const Icon(Icons.search_rounded),
                    hintText: 'Tìm intent hoặc câu ví dụ',
                    isDense: true,
                    border: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(14),
                    ),
                  ),
                ),
              ),
              SizedBox(
                height: 54,
                child: ListView.separated(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 16,
                    vertical: 8,
                  ),
                  scrollDirection: Axis.horizontal,
                  itemCount: _categories.length,
                  separatorBuilder: (_, _) => const SizedBox(width: 8),
                  itemBuilder: (context, index) {
                    final category = _categories[index];
                    return ChoiceChip(
                      label: Text(category),
                      selected: category == _selectedCategory,
                      onSelected: (_) =>
                          setState(() => _selectedCategory = category),
                    );
                  },
                ),
              ),
              Padding(
                padding: const EdgeInsets.fromLTRB(20, 0, 20, 8),
                child: Text(
                  '${items.length} câu mẫu',
                  style: theme.textTheme.labelMedium?.copyWith(
                    color: colors.onSurfaceVariant,
                  ),
                ),
              ),
              Expanded(
                child: items.isEmpty
                    ? Center(
                        child: Text(
                          'Không tìm thấy câu mẫu phù hợp.',
                          style: TextStyle(color: colors.onSurfaceVariant),
                        ),
                      )
                    : ListView.separated(
                        padding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
                        itemCount: items.length,
                        separatorBuilder: (_, _) => const SizedBox(height: 8),
                        itemBuilder: (context, index) {
                          final item = items[index];
                          final statusColor = _statusColor(item.status, colors);
                          return Card(
                            elevation: 0,
                            color: colors.surfaceContainerLow,
                            shape: RoundedRectangleBorder(
                              borderRadius: BorderRadius.circular(14),
                              side: BorderSide(color: colors.outlineVariant),
                            ),
                            child: Padding(
                              padding: const EdgeInsets.fromLTRB(14, 12, 10, 8),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Row(
                                    children: [
                                      Expanded(
                                        child: Text(
                                          item.intent,
                                          style: theme.textTheme.labelLarge
                                              ?.copyWith(
                                                fontWeight: FontWeight.bold,
                                                fontFamily: 'monospace',
                                              ),
                                        ),
                                      ),
                                      Container(
                                        padding: const EdgeInsets.symmetric(
                                          horizontal: 8,
                                          vertical: 4,
                                        ),
                                        decoration: BoxDecoration(
                                          color: statusColor.withAlpha(24),
                                          borderRadius: BorderRadius.circular(
                                            20,
                                          ),
                                        ),
                                        child: Text(
                                          _statusLabel(item.status),
                                          style: theme.textTheme.labelSmall
                                              ?.copyWith(
                                                color: statusColor,
                                                fontWeight: FontWeight.w600,
                                              ),
                                        ),
                                      ),
                                    ],
                                  ),
                                  const SizedBox(height: 8),
                                  Text(
                                    '“${item.example}”',
                                    style: theme.textTheme.bodyMedium,
                                  ),
                                  Align(
                                    alignment: Alignment.centerRight,
                                    child: TextButton.icon(
                                      onPressed: () =>
                                          _useExample(item.example),
                                      icon: const Icon(
                                        Icons.edit_note_rounded,
                                        size: 18,
                                      ),
                                      label: const Text('Dùng câu mẫu'),
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          );
                        },
                      ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
