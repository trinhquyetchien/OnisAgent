import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import '../services/app_data_service.dart';
import '../theme/app_theme.dart';
import '../models/models.dart';
import '../services/alarm_service.dart';

class DeadlinesScreen extends StatelessWidget {
  const DeadlinesScreen({super.key});

  Future<void> _setClockAlarm(BuildContext context) async {
    final time = await showTimePicker(
      context: context,
      initialTime: TimeOfDay.now(),
    );
    if (time == null || !context.mounted) return;
    try {
      await AlarmService().setAlarm(hour: time.hour, minute: time.minute);
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              'Đã cài báo thức ${time.format(context)} trong ứng dụng Đồng hồ.',
            ),
          ),
        );
      }
    } on Exception catch (error) {
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Không cài được báo thức: $error')),
        );
      }
    }
  }

  Future<void> _setTimer(BuildContext context) async {
    var enteredMinutes = '';
    final minutes = await showDialog<int>(
      context: context,
      builder: (dialogContext) => StatefulBuilder(
        builder: (context, setDialogState) {
          final value = int.tryParse(enteredMinutes);
          return AlertDialog(
            title: const Text('Hẹn giờ'),
            content: TextField(
              autofocus: true,
              keyboardType: TextInputType.number,
              onChanged: (value) =>
                  setDialogState(() => enteredMinutes = value),
              decoration: const InputDecoration(labelText: 'Số phút (1–1440)'),
            ),
            actions: [
              TextButton(
                onPressed: () => Navigator.pop(dialogContext),
                child: const Text('Hủy'),
              ),
              FilledButton(
                onPressed: (value != null && value > 0 && value <= 1440)
                    ? () => Navigator.pop(dialogContext, value)
                    : null,
                child: const Text('Cài'),
              ),
            ],
          );
        },
      ),
    );
    if (minutes == null || minutes <= 0 || minutes > 1440 || !context.mounted) {
      return;
    }
    try {
      await AlarmService().setAlarm(durationMinutes: minutes);
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Đã cài hẹn giờ sau $minutes phút.')),
        );
      }
    } on Exception catch (error) {
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Không cài được hẹn giờ: $error')),
        );
      }
    }
  }

  Future<void> _showAlarms(BuildContext context) async {
    try {
      await AlarmService().showAlarms();
    } on Exception catch (error) {
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Không mở được Đồng hồ: $error')),
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final isDark = theme.brightness == Brightness.dark;
    final dataService = AppDataService();

    return ListenableBuilder(
      listenable: dataService,
      builder: (context, _) {
        final now = DateTime.now();
        final tasksWithDeadlines =
            dataService.tasks.where((t) => t.deadline != null).toList()
              ..sort((a, b) => a.deadline!.compareTo(b.deadline!));

        // Grouping
        final overdue = tasksWithDeadlines
            .where((t) => !t.isCompleted && t.deadline!.isBefore(now))
            .toList();
        final dueWithin24h = tasksWithDeadlines
            .where(
              (t) =>
                  !t.isCompleted &&
                  !t.deadline!.isBefore(now) &&
                  t.deadline!.difference(now).inHours <= 24,
            )
            .toList();
        final dueThisWeek = tasksWithDeadlines
            .where(
              (t) =>
                  !t.isCompleted &&
                  t.deadline!.difference(now).inHours > 24 &&
                  t.deadline!.difference(now).inDays <= 7,
            )
            .toList();
        final dueLater = tasksWithDeadlines
            .where(
              (t) => !t.isCompleted && t.deadline!.difference(now).inDays > 7,
            )
            .toList();
        final completed = tasksWithDeadlines
            .where((t) => t.isCompleted)
            .toList();

        final totalTracked = tasksWithDeadlines.length;
        final completionRate = totalTracked > 0
            ? (completed.length / totalTracked)
            : 0.0;

        return SingleChildScrollView(
          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 20),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // Header
              Text(
                'Deadline',
                style: TextStyle(
                  fontSize: 22,
                  fontWeight: FontWeight.bold,
                  color: theme.colorScheme.onSurface,
                ),
              ),
              const SizedBox(height: 4),
              Text(
                'Các việc có hạn hoàn thành',
                style: TextStyle(
                  color: isDark
                      ? const Color(0xFF94A3B8)
                      : const Color(0xFF64748B),
                  fontSize: 13,
                ),
              ),
              const SizedBox(height: 20),
              Wrap(
                spacing: 8,
                children: [
                  FilledButton.icon(
                    onPressed: () => _setClockAlarm(context),
                    icon: const Icon(Icons.alarm_add_rounded),
                    label: const Text('Cài báo thức'),
                  ),
                  OutlinedButton.icon(
                    onPressed: () => _setTimer(context),
                    icon: const Icon(Icons.timer_outlined),
                    label: const Text('Hẹn giờ sau…'),
                  ),
                  TextButton.icon(
                    onPressed: () => _showAlarms(context),
                    icon: const Icon(Icons.alarm_rounded),
                    label: const Text('Xem báo thức'),
                  ),
                ],
              ),
              const SizedBox(height: 16),

              // Progress Overview Card
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(18),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Expanded(
                            child: Text(
                              'Tiến độ',
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: TextStyle(
                                fontWeight: FontWeight.bold,
                                fontSize: 14,
                                color: theme.colorScheme.onSurface,
                              ),
                            ),
                          ),
                          Text(
                            '${(completionRate * 100).toInt()}%',
                            style: const TextStyle(
                              color: AppColors.primary,
                              fontWeight: FontWeight.bold,
                              fontSize: 16,
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 12),
                      ClipRRect(
                        borderRadius: BorderRadius.circular(6),
                        child: LinearProgressIndicator(
                          value: completionRate,
                          minHeight: 8,
                          backgroundColor: isDark
                              ? const Color(0xFF334155)
                              : const Color(0xFFE2E8F0),
                          valueColor: const AlwaysStoppedAnimation<Color>(
                            AppColors.primary,
                          ),
                        ),
                      ),
                      const SizedBox(height: 12),
                      Wrap(
                        spacing: 12,
                        runSpacing: 4,
                        alignment: WrapAlignment.spaceBetween,
                        children: [
                          Text(
                            '${completed.length}/$totalTracked hoàn thành',
                            style: TextStyle(
                              color: isDark
                                  ? const Color(0xFF94A3B8)
                                  : const Color(0xFF64748B),
                              fontSize: 12,
                            ),
                          ),
                          Text(
                            dueWithin24h.isNotEmpty
                                ? '${dueWithin24h.length} việc trong 24 giờ'
                                : 'Không có việc sắp hạn',
                            style: TextStyle(
                              color: theme.colorScheme.onSurfaceVariant,
                              fontSize: 12,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 24),

              // 1. Overdue Section (if any)
              if (overdue.isNotEmpty) ...[
                _buildSectionHeader('Quá hạn', overdue.length),
                const SizedBox(height: 8),
                ...overdue.map(
                  (t) => _buildDeadlineItem(
                    context,
                    t,
                    dataService,
                    now,
                    isOverdue: true,
                  ),
                ),
                const SizedBox(height: 24),
              ],

              // 2. Due within 24 hours (Urgent)
              if (dueWithin24h.isNotEmpty) ...[
                _buildSectionHeader('Trong 24 giờ', dueWithin24h.length),
                const SizedBox(height: 8),
                ...dueWithin24h.map(
                  (t) => _buildDeadlineItem(context, t, dataService, now),
                ),
                const SizedBox(height: 24),
              ],

              // 3. Due this week
              if (dueThisWeek.isNotEmpty) ...[
                _buildSectionHeader('Trong tuần', dueThisWeek.length),
                const SizedBox(height: 8),
                ...dueThisWeek.map(
                  (t) => _buildDeadlineItem(context, t, dataService, now),
                ),
                const SizedBox(height: 24),
              ],

              // 4. Due later
              if (dueLater.isNotEmpty) ...[
                _buildSectionHeader('Sau tuần này', dueLater.length),
                const SizedBox(height: 8),
                ...dueLater.map(
                  (t) => _buildDeadlineItem(context, t, dataService, now),
                ),
                const SizedBox(height: 24),
              ],

              // 5. Completed Deadlines
              if (completed.isNotEmpty) ...[
                _buildSectionHeader('Hoàn thành', completed.length),
                const SizedBox(height: 8),
                ...completed.map(
                  (t) => _buildDeadlineItem(
                    context,
                    t,
                    dataService,
                    now,
                    isCompleted: true,
                  ),
                ),
              ],
            ],
          ),
        );
      },
    );
  }

  Widget _buildSectionHeader(String title, int count) {
    return Row(
      children: [
        Text(
          title,
          style: TextStyle(fontSize: 15, fontWeight: FontWeight.w600),
        ),
        const SizedBox(width: 8),
        Text('$count', style: const TextStyle(fontSize: 13)),
      ],
    );
  }

  Widget _buildDeadlineItem(
    BuildContext context,
    TaskItem task,
    AppDataService service,
    DateTime now, {
    bool isOverdue = false,
    bool isCompleted = false,
  }) {
    final theme = Theme.of(context);
    final isDark = theme.brightness == Brightness.dark;

    final diff = task.deadline!.difference(now);
    String countdownText;

    if (isCompleted) {
      countdownText = 'Đã xong';
    } else if (isOverdue) {
      final hoursAgo = (-diff.inHours);
      countdownText = hoursAgo < 24
          ? 'Quá hạn ${hoursAgo}h'
          : 'Quá hạn ${(-diff.inDays)} ngày';
    } else if (diff.inHours <= 1) {
      countdownText = 'Còn ${diff.inMinutes} phút';
    } else if (diff.inHours <= 24) {
      countdownText = 'Còn ${diff.inHours} giờ';
    } else {
      countdownText = 'Còn ${diff.inDays} ngày';
    }

    return Card(
      margin: const EdgeInsets.only(bottom: 10),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(14),
        side: BorderSide(color: theme.colorScheme.outline),
      ),
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.center,
          children: [
            Checkbox(
              value: task.isCompleted,
              activeColor: AppColors.accent,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(6),
              ),
              onChanged: (_) => service.toggleTask(task.id),
            ),
            const SizedBox(width: 8),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    task.title,
                    style: TextStyle(
                      fontSize: 14,
                      fontWeight: FontWeight.w600,
                      color: isCompleted
                          ? (isDark
                                ? const Color(0xFF64748B)
                                : const Color(0xFF94A3B8))
                          : theme.colorScheme.onSurface,
                      decoration: isCompleted
                          ? TextDecoration.lineThrough
                          : null,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Row(
                    children: [
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 6,
                          vertical: 2,
                        ),
                        decoration: BoxDecoration(
                          color: isDark
                              ? const Color(0xFF334155)
                              : const Color(0xFFF1F5F9),
                          borderRadius: BorderRadius.circular(4),
                        ),
                        child: Text(
                          task.category,
                          style: TextStyle(
                            fontSize: 10,
                            color: isDark
                                ? const Color(0xFFCBD5E1)
                                : const Color(0xFF475569),
                          ),
                        ),
                      ),
                      const SizedBox(width: 8),
                      Text(
                        DateFormat(
                          'dd/MM/yyyy HH:mm',
                          'vi',
                        ).format(task.deadline!),
                        style: TextStyle(
                          fontSize: 11,
                          color: isDark
                              ? const Color(0xFF94A3B8)
                              : const Color(0xFF64748B),
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
            const SizedBox(width: 8),
            Text(
              countdownText,
              style: TextStyle(
                fontSize: 11,
                fontWeight: FontWeight.w600,
                color: theme.colorScheme.onSurfaceVariant,
              ),
            ),
          ],
        ),
      ),
    );
  }
}
