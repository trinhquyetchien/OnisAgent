import 'package:flutter/material.dart';

import '../services/api_service.dart';
import '../services/app_data_service.dart';
import 'domain_records_screen.dart';
import 'tasks_screen.dart';

class TaskHubScreen extends StatelessWidget {
  const TaskHubScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return DefaultTabController(
      length: 6,
      child: Column(
        children: [
          Material(
            color: theme.colorScheme.surface,
            child: const TabBar(
              isScrollable: true,
              tabs: [
                Tab(text: 'Công việc'),
                Tab(text: 'Sự kiện'),
                Tab(text: 'Nhắc nhở'),
                Tab(text: 'Kế hoạch'),
                Tab(text: 'Phiên làm việc'),
                Tab(text: 'Đã ghi nhớ'),
              ],
            ),
          ),
          const Expanded(
            child: TabBarView(
              children: [
                TasksScreen(),
                _TaskEventsScreen(),
                DomainRecordsScreen(
                  collection: 'reminders',
                  title: 'Nhắc nhở',
                  primaryField: 'title',
                  fields: [
                    DomainRecordField(
                      key: 'title',
                      label: 'Nội dung nhắc',
                      required: true,
                    ),
                    DomainRecordField(key: 'due_date', label: 'Ngày nhắc'),
                    DomainRecordField(key: 'recurrence', label: 'Lặp lại'),
                    DomainRecordField(key: 'note', label: 'Ghi chú'),
                    DomainRecordField(
                      key: 'status',
                      label: 'Trạng thái',
                      type: DomainFieldType.choice,
                      choices: ['active', 'completed'],
                    ),
                  ],
                ),
                DomainRecordsScreen(
                  collection: 'plans',
                  title: 'Kế hoạch',
                  primaryField: 'title',
                  fields: [
                    DomainRecordField(key: 'title', label: 'Tên kế hoạch'),
                    DomainRecordField(key: 'kind', label: 'Loại kế hoạch'),
                    DomainRecordField(key: 'description', label: 'Mô tả'),
                    DomainRecordField(
                      key: 'budget',
                      label: 'Ngân sách (đ)',
                      type: DomainFieldType.amount,
                    ),
                    DomainRecordField(
                      key: 'principal',
                      label: 'Tiền vay (đ)',
                      type: DomainFieldType.amount,
                    ),
                    DomainRecordField(
                      key: 'monthly_payment',
                      label: 'Trả mỗi tháng (đ)',
                      type: DomainFieldType.amount,
                    ),
                    DomainRecordField(
                      key: 'term_months',
                      label: 'Thời hạn (tháng)',
                      type: DomainFieldType.amount,
                    ),
                    DomainRecordField(
                      key: 'annual_rate_percent',
                      label: 'Lãi suất (%/năm)',
                    ),
                    DomainRecordField(
                      key: 'status',
                      label: 'Trạng thái',
                      type: DomainFieldType.choice,
                      choices: ['draft', 'pending_confirmation', 'approved'],
                    ),
                  ],
                ),
                DomainRecordsScreen(
                  collection: 'work_sessions',
                  title: 'Phiên làm việc',
                  primaryField: 'title',
                  fields: [
                    DomainRecordField(
                      key: 'title',
                      label: 'Công việc',
                      required: true,
                    ),
                    DomainRecordField(
                      key: 'duration_minutes',
                      label: 'Thời lượng (phút)',
                      type: DomainFieldType.amount,
                      required: true,
                    ),
                    DomainRecordField(key: 'note', label: 'Ghi chú'),
                  ],
                ),
                DomainRecordsScreen(
                  collection: 'user_memories',
                  title: 'Thông tin đã ghi nhớ',
                  primaryField: 'content',
                  fields: [
                    DomainRecordField(
                      key: 'content',
                      label: 'Thông tin',
                      required: true,
                    ),
                  ],
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _TaskEventsScreen extends StatefulWidget {
  const _TaskEventsScreen();

  @override
  State<_TaskEventsScreen> createState() => _TaskEventsScreenState();
}

class _TaskEventsScreenState extends State<_TaskEventsScreen> {
  final ApiService _api = ApiService();
  List<Map<String, dynamic>> _events = [];
  bool _loading = true;
  String? _error;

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
      final tasks = await _api.listTasks();
      if (!mounted) return;
      setState(() {
        _events = tasks
            .whereType<Map<String, dynamic>>()
            .where((task) => task['is_event'] == true)
            .toList(growable: false);
      });
    } on Exception catch (error) {
      if (mounted) setState(() => _error = error.toString());
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _createEvent([Map<String, dynamic>? event]) async {
    final title = TextEditingController(text: event?['title']?.toString());
    final startTime = TextEditingController(
      text: event?['start_time']?.toString(),
    );
    final location = TextEditingController(
      text: event?['location']?.toString(),
    );
    final saved = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(event == null ? 'Tạo sự kiện' : 'Sửa sự kiện'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            TextField(
              controller: title,
              decoration: const InputDecoration(labelText: 'Tên sự kiện'),
            ),
            TextField(
              controller: startTime,
              decoration: const InputDecoration(
                labelText: 'Thời gian',
                hintText: 'Ví dụ: 2026-12-20 14:00',
              ),
            ),
            TextField(
              controller: location,
              decoration: const InputDecoration(labelText: 'Địa điểm'),
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Hủy'),
          ),
          FilledButton(
            onPressed: () async {
              if (title.text.trim().isEmpty || startTime.text.trim().isEmpty) {
                return;
              }
              try {
                final values = {
                  'is_event': true,
                  'start_time': startTime.text.trim(),
                  'location': location.text.trim(),
                };
                if (event == null) {
                  await _api.createTask(
                    title: title.text.trim(),
                    deadline: startTime.text.trim(),
                    category: 'Sự kiện',
                    extraValues: values,
                  );
                } else {
                  await _api.updateTask(
                    id: event['id'].toString(),
                    title: title.text.trim(),
                    deadline: startTime.text.trim(),
                    category: 'Sự kiện',
                    extraValues: values,
                  );
                }
                if (context.mounted) Navigator.pop(context, true);
              } on Exception catch (error) {
                if (context.mounted) {
                  ScaffoldMessenger.of(
                    context,
                  ).showSnackBar(SnackBar(content: Text(error.toString())));
                }
              }
            },
            child: const Text('Lưu'),
          ),
        ],
      ),
    );
    title.dispose();
    startTime.dispose();
    location.dispose();
    if (saved == true) {
      await _load();
      await AppDataService().refresh();
    }
  }

  Future<void> _deleteEvent(Map<String, dynamic> event) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Xóa sự kiện?'),
        content: Text(event['title']?.toString() ?? 'Sự kiện'),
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
    await AppDataService().deleteTask(event['id'].toString());
    if (!mounted) return;
    final error = AppDataService().errorMessage;
    await _load();
    if (mounted && error != null) setState(() => _error = error);
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(20, 12, 20, 8),
          child: Row(
            children: [
              Expanded(
                child: Text(
                  'Sự kiện trong ứng dụng',
                  style: theme.textTheme.titleLarge,
                ),
              ),
              IconButton(
                onPressed: _loading ? null : _load,
                icon: const Icon(Icons.refresh_rounded),
              ),
              FilledButton.icon(
                onPressed: _createEvent,
                icon: const Icon(Icons.add_rounded),
                label: const Text('Thêm sự kiện'),
              ),
            ],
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
              : _events.isEmpty
              ? const Center(child: Text('Chưa có sự kiện nào được lưu.'))
              : ListView.separated(
                  padding: const EdgeInsets.all(16),
                  itemCount: _events.length,
                  separatorBuilder: (_, _) => const SizedBox(height: 8),
                  itemBuilder: (context, index) {
                    final event = _events[index];
                    return Card(
                      child: ListTile(
                        leading: const Icon(Icons.event_outlined),
                        title: Text(event['title']?.toString() ?? 'Sự kiện'),
                        subtitle: Text(
                          [
                                event['start_time']?.toString(),
                                event['location']?.toString(),
                              ]
                              .whereType<String>()
                              .where((value) => value.isNotEmpty)
                              .join(' • '),
                        ),
                        trailing: PopupMenuButton<String>(
                          onSelected: (action) {
                            if (action == 'edit') _createEvent(event);
                            if (action == 'delete') _deleteEvent(event);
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
