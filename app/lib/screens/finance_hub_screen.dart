import 'package:flutter/material.dart';

import 'domain_records_screen.dart';
import 'finance_screen.dart';

class FinanceHubScreen extends StatelessWidget {
  const FinanceHubScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return DefaultTabController(
      length: 5,
      child: Column(
        children: [
          Material(
            color: theme.colorScheme.surface,
            child: const TabBar(
              isScrollable: true,
              tabs: [
                Tab(text: 'Giao dịch'),
                Tab(text: 'Ngân sách'),
                Tab(text: 'Nợ'),
                Tab(text: 'Tiết kiệm'),
                Tab(text: 'Lịch sử trả nợ'),
              ],
            ),
          ),
          const Expanded(
            child: TabBarView(
              children: [
                FinanceScreen(),
                DomainRecordsScreen(
                  collection: 'budgets',
                  title: 'Ngân sách',
                  primaryField: 'category',
                  fields: [
                    DomainRecordField(
                      key: 'category',
                      label: 'Danh mục',
                      required: true,
                    ),
                    DomainRecordField(
                      key: 'limit_amount',
                      label: 'Hạn mức (đ)',
                      type: DomainFieldType.amount,
                      required: true,
                    ),
                    DomainRecordField(key: 'period', label: 'Kỳ ngân sách'),
                    DomainRecordField(key: 'status', label: 'Trạng thái'),
                  ],
                ),
                DomainRecordsScreen(
                  collection: 'debts',
                  title: 'Sổ nợ',
                  primaryField: 'person',
                  fields: [
                    DomainRecordField(
                      key: 'person',
                      label: 'Người liên quan',
                      required: true,
                    ),
                    DomainRecordField(
                      key: 'amount',
                      label: 'Số tiền (đ)',
                      type: DomainFieldType.amount,
                      required: true,
                    ),
                    DomainRecordField(
                      key: 'debt_type',
                      label: 'Loại khoản nợ',
                      type: DomainFieldType.choice,
                      choices: ['lend', 'borrow'],
                    ),
                    DomainRecordField(key: 'due_date', label: 'Ngày hẹn trả'),
                    DomainRecordField(key: 'note', label: 'Ghi chú'),
                    DomainRecordField(
                      key: 'status',
                      label: 'Trạng thái',
                      type: DomainFieldType.choice,
                      choices: ['open', 'partial', 'repaid'],
                    ),
                  ],
                ),
                DomainRecordsScreen(
                  collection: 'savings_goals',
                  title: 'Mục tiêu tiết kiệm',
                  primaryField: 'title',
                  fields: [
                    DomainRecordField(
                      key: 'title',
                      label: 'Tên mục tiêu',
                      required: true,
                    ),
                    DomainRecordField(
                      key: 'target_amount',
                      label: 'Số tiền mục tiêu (đ)',
                      type: DomainFieldType.amount,
                      required: true,
                    ),
                    DomainRecordField(
                      key: 'current_amount',
                      label: 'Đã tiết kiệm (đ)',
                      type: DomainFieldType.amount,
                    ),
                    DomainRecordField(
                      key: 'deadline_date',
                      label: 'Ngày dự kiến đạt',
                      type: DomainFieldType.date,
                    ),
                  ],
                ),
                DomainRecordsScreen(
                  collection: 'debt_repayments',
                  title: 'Lịch sử trả nợ',
                  primaryField: 'person',
                  fields: [
                    DomainRecordField(
                      key: 'person',
                      label: 'Người liên quan',
                      required: true,
                    ),
                    DomainRecordField(
                      key: 'amount',
                      label: 'Đã trả (đ)',
                      type: DomainFieldType.amount,
                      required: true,
                    ),
                    DomainRecordField(
                      key: 'remaining_amount',
                      label: 'Dư nợ sau khi trả (đ)',
                      type: DomainFieldType.amount,
                    ),
                    DomainRecordField(key: 'debt_type', label: 'Loại khoản nợ'),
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
