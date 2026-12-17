import 'package:fl_chart/fl_chart.dart';
import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import '../models/models.dart';
import '../theme/app_theme.dart';

/// Charts use stored transactions only; an empty month stays empty.
class DashboardCharts extends StatelessWidget {
  const DashboardCharts({required this.transactions, super.key});

  final List<TransactionItem> transactions;

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(
      builder: (context, constraints) {
        final wide = constraints.maxWidth >= 750;
        final trend = _trend(context);
        final categories = _categories(context);
        return wide
            ? Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Expanded(flex: 3, child: trend),
                  const SizedBox(width: 12),
                  Expanded(flex: 2, child: categories),
                ],
              )
            : Column(children: [trend, const SizedBox(height: 12), categories]);
      },
    );
  }

  Widget _panel(
    BuildContext context,
    String title,
    String subtitle,
    Widget child,
  ) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              title,
              style: Theme.of(
                context,
              ).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold),
            ),
            const SizedBox(height: 3),
            Text(subtitle, style: Theme.of(context).textTheme.bodySmall),
            const SizedBox(height: 16),
            child,
          ],
        ),
      ),
    );
  }

  Widget _trend(BuildContext context) {
    final now = DateTime.now();
    final months = List.generate(
      6,
      (index) => DateTime(now.year, now.month - 5 + index),
    );
    double sum(DateTime month, bool income) => transactions
        .where(
          (item) =>
              item.date.year == month.year &&
              item.date.month == month.month &&
              item.isIncome == income,
        )
        .fold<double>(0, (total, item) => total + item.amount);
    final groups = List.generate(
      months.length,
      (index) => BarChartGroupData(
        x: index,
        barsSpace: 4,
        barRods: [
          BarChartRodData(
            toY: sum(months[index], true),
            width: 10,
            color: AppColors.primary,
            borderRadius: BorderRadius.circular(4),
          ),
          BarChartRodData(
            toY: sum(months[index], false),
            width: 10,
            color: AppColors.primaryLight,
            borderRadius: BorderRadius.circular(4),
          ),
        ],
      ),
    );
    final maxValue = groups
        .expand((group) => group.barRods)
        .fold<double>(0, (max, rod) => rod.toY > max ? rod.toY : max);
    return _panel(
      context,
      'Dòng tiền 6 tháng',
      'Thu nhập và chi tiêu theo tháng',
      Column(
        children: [
          Row(
            children: [
              _legend(AppColors.primary, 'Thu'),
              const SizedBox(width: 14),
              _legend(AppColors.primaryLight, 'Chi'),
            ],
          ),
          const SizedBox(height: 14),
          SizedBox(
            height: 180,
            child: BarChart(
              BarChartData(
                maxY: maxValue == 0 ? 1 : maxValue * 1.2,
                barGroups: groups,
                gridData: const FlGridData(show: false),
                borderData: FlBorderData(show: false),
                titlesData: FlTitlesData(
                  topTitles: const AxisTitles(
                    sideTitles: SideTitles(showTitles: false),
                  ),
                  rightTitles: const AxisTitles(
                    sideTitles: SideTitles(showTitles: false),
                  ),
                  leftTitles: const AxisTitles(
                    sideTitles: SideTitles(showTitles: false),
                  ),
                  bottomTitles: AxisTitles(
                    sideTitles: SideTitles(
                      showTitles: true,
                      getTitlesWidget: (value, meta) {
                        final index = value.toInt();
                        if (index < 0 || index >= months.length) {
                          return const SizedBox.shrink();
                        }
                        return Padding(
                          padding: const EdgeInsets.only(top: 6),
                          child: Text(
                            'T${months[index].month}',
                            style: const TextStyle(fontSize: 11),
                          ),
                        );
                      },
                    ),
                  ),
                ),
              ),
            ),
          ),
          if (maxValue == 0)
            const Padding(
              padding: EdgeInsets.only(top: 8),
              child: Text('Chưa có giao dịch trong 6 tháng gần đây.'),
            ),
        ],
      ),
    );
  }

  Widget _categories(BuildContext context) {
    final now = DateTime.now();
    final totals = <String, double>{};
    for (final item in transactions.where(
      (item) =>
          !item.isIncome &&
          item.date.year == now.year &&
          item.date.month == now.month,
    )) {
      totals.update(
        item.category,
        (value) => value + item.amount,
        ifAbsent: () => item.amount,
      );
    }
    final categories = totals.entries.where((entry) => entry.value > 0).toList()
      ..sort((a, b) => b.value.compareTo(a.value));
    const colors = [
      AppColors.primary,
      AppColors.accent,
      AppColors.primaryLight,
      AppColors.info,
      AppColors.warning,
      Color(0xFF9B7DCF),
    ];
    final money = NumberFormat.compactCurrency(
      locale: 'vi_VN',
      symbol: '₫',
      decimalDigits: 0,
    );
    return _panel(
      context,
      'Chi theo danh mục',
      'Tháng ${now.month}/${now.year}',
      categories.isEmpty
          ? const SizedBox(
              height: 210,
              child: Center(child: Text('Chưa có khoản chi trong tháng.')),
            )
          : Column(
              children: [
                SizedBox(
                  height: 150,
                  child: PieChart(
                    PieChartData(
                      centerSpaceRadius: 42,
                      sectionsSpace: 3,
                      sections: List.generate(
                        categories.length,
                        (index) => PieChartSectionData(
                          value: categories[index].value,
                          color: colors[index % colors.length],
                          radius: 28,
                          showTitle: false,
                        ),
                      ),
                    ),
                  ),
                ),
                const SizedBox(height: 8),
                for (var index = 0; index < categories.length; index++)
                  Padding(
                    padding: const EdgeInsets.symmetric(vertical: 2),
                    child: Row(
                      children: [
                        Expanded(
                          child: _legend(
                            colors[index % colors.length],
                            categories[index].key,
                          ),
                        ),
                        Text(
                          money.format(categories[index].value),
                          style: const TextStyle(
                            fontWeight: FontWeight.w600,
                            fontSize: 12,
                          ),
                        ),
                      ],
                    ),
                  ),
              ],
            ),
    );
  }

  Widget _legend(Color color, String label) => Row(
    mainAxisSize: MainAxisSize.min,
    children: [
      Container(
        width: 9,
        height: 9,
        decoration: BoxDecoration(
          color: color,
          borderRadius: BorderRadius.circular(3),
        ),
      ),
      const SizedBox(width: 6),
      Flexible(
        child: Text(
          label,
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
          style: const TextStyle(fontSize: 12),
        ),
      ),
    ],
  );
}
