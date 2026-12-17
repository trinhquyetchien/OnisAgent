import 'dart:async';
import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import '../theme/app_theme.dart';
import '../services/app_data_service.dart';
import '../services/api_service.dart';
import '../services/auth/auth_state_notifier.dart';
import '../services/voice_service.dart';
import '../services/alarm_service.dart';
import '../models/models.dart';
import 'intent_examples_sheet.dart';

class AssistantScreen extends StatefulWidget {
  const AssistantScreen({super.key});

  @override
  State<AssistantScreen> createState() => _AssistantScreenState();
}

class _AssistantScreenState extends State<AssistantScreen>
    with AutomaticKeepAliveClientMixin {
  final TextEditingController _controller = TextEditingController();
  final ScrollController _scrollController = ScrollController();
  final VoiceChatService _voiceService = VoiceChatService();
  late final ApiService _apiService;
  bool _isLoading = false;
  bool _isListeningVoice = false;
  bool _voiceInitialized = false;
  bool _voiceAvailable = false;
  bool _pushToTalkActive = false;
  bool _isFinishingVoice = false;
  String _voiceTranscript = '';

  @override
  bool get wantKeepAlive => true;

  final List<String> _quickPrompts = [
    'Ghi chi cà phê 35k',
    'Tạo task kiểm tra code AI4Life',
    'Trích 500k vào quỹ Laptop AI',
    'Xem tổng chi tiêu tháng này',
  ];

  @override
  void initState() {
    super.initState();
    _apiService = ApiService();
  }

  @override
  void dispose() {
    _controller.dispose();
    _scrollController.dispose();
    if (_voiceInitialized) {
      unawaited(_voiceService.stopSpeaking());
    }
    super.dispose();
  }

  Future<void> _sendMessage([
    String? overrideText,
    String responseMode = 'text',
  ]) async {
    final text = (overrideText ?? _controller.text).trim();
    if (text.isEmpty) return;

    final requestUserId = AuthStateNotifier().currentUser?.id;
    final dataService = AppDataService();
    final userMsg = ChatMessage(text: text, isUser: true, time: DateTime.now());

    dataService.addChatMessage(userMsg);
    if (overrideText == null) {
      _controller.clear();
    }
    setState(() {
      _isLoading = true;
    });
    _scrollToBottom();

    final idempotencyKey = 'chat_${DateTime.now().microsecondsSinceEpoch}';
    try {
      final response = await _apiService.sendMessage(
        text: text,
        userId: requestUserId,
        idempotencyKey: idempotencyKey,
        responseMode: responseMode,
      );
      if (!mounted || AuthStateNotifier().currentUser?.id != requestUserId) {
        return;
      }

      if (response.status == 'READY') {
        await _syncLocalDashboard(dataService);
      } else if (response.requiresHitl) {
        final action =
            response.data['hitl_action']?.toString() ??
            switch (response.intent) {
              final intent when intent.startsWith('task.delete') =>
                'task_delete',
              final intent when intent.startsWith('finance.transfer') =>
                'transfer',
              final intent when intent.startsWith('finance.savings_goal') =>
                'savings_create',
              'finance.delete_transaction' => 'transaction_delete',
              'finance.delete_budget' => 'budget_delete',
              'finance.delete_saving_goal' => 'savings_delete',
              'task.delete_event' => 'event_delete',
              'task.delete_reminder' => 'reminder_delete',
              final intent
                  when intent.startsWith('finance.loan_installment_plan') ||
                      intent.startsWith('finance.loan.calculate') =>
                'loan_apply',
              _ => 'chat_confirm',
            };
        final directAction = action != 'chat_confirm';
        final responsePayload = response.data['hitl_payload'];
        final payload = responsePayload is Map<String, dynamic>
            ? Map<String, dynamic>.from(responsePayload)
            : Map<String, dynamic>.from(response.slots);
        if (action == 'task_delete' &&
            payload['task_id'] == null &&
            payload['title'] == null &&
            payload['task_name'] != null) {
          payload['title'] = payload['task_name'];
        }
        dataService.addChatHitlProposal(
          action: action,
          payload: directAction
              ? payload
              : {'text': text, 'slots': response.slots},
          title: 'Xác nhận thao tác',
          details: response.reply,
          idempotencyKey:
              response.data['idempotency_key']?.toString() ?? idempotencyKey,
        );
      }

      var replyText = response.reply;
      final alarmRequest = response.data['alarm_request'];
      if (alarmRequest is Map<String, dynamic>) {
        try {
          await AlarmService().setAlarm(
            hour: (alarmRequest['hour'] as num?)?.toInt(),
            minute: (alarmRequest['minute'] as num?)?.toInt(),
            durationMinutes: (alarmRequest['duration_minutes'] as num?)
                ?.toInt(),
            label: alarmRequest['label']?.toString() ?? 'Báo thức Onis',
          );
          replyText = replyText.replaceFirst('Đang cài', 'Đã cài');
        } on Exception catch (error) {
          replyText = 'Không cài được báo thức trên điện thoại: $error';
        }
      }
      final botMsg = ChatMessage(
        text: replyText,
        isUser: false,
        time: DateTime.now(),
        pathBadge: response.path,
        fastPathTag: response.path,
        intentTag: response.intent,
        confidence: response.confidence,
        latencyMs: response.latencyMs,
        quickReplies: response.quickReplies,
        status: response.status,
      );
      dataService.addChatMessage(botMsg);
      if (responseMode == 'voice') {
        try {
          await _voiceService.speak(replyText);
        } on Exception catch (error) {
          _showVoiceError('Không thể phát giọng đọc: $error');
        }
      }
    } on Exception catch (e) {
      if (!mounted || AuthStateNotifier().currentUser?.id != requestUserId) {
        return;
      }
      _handleOfflineFallback(text, dataService, e);
    } finally {
      if (mounted) {
        setState(() => _isLoading = false);
        _scrollToBottom();
      }
    }
  }

  Future<void> _syncLocalDashboard(AppDataService dataService) async {
    await dataService.refresh();
  }

  void _showIntentExamples() {
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      backgroundColor: Colors.transparent,
      builder: (_) => IntentExamplesSheet(
        onUseExample: (example) {
          _controller.text = example;
          _controller.selection = TextSelection.collapsed(
            offset: example.length,
          );
        },
      ),
    );
  }

  Future<void> _approveProposal(
    HitlActionProposal proposal,
    AppDataService service,
  ) async {
    final requestUserId = AuthStateNotifier().currentUser?.id;
    if (proposal.actionType != 'chat_confirm') {
      await service.approveHitlProposal(proposal.id);
      return;
    }

    try {
      final slots = proposal.payload['slots'];
      final response = await _apiService.sendMessage(
        text: proposal.payload['text']?.toString() ?? '',
        slots: slots is Map<String, dynamic> ? slots : null,
        userConfirmed: true,
        idempotencyKey: proposal.idempotencyKey,
        userId: requestUserId,
      );
      if (!mounted || AuthStateNotifier().currentUser?.id != requestUserId) {
        return;
      }
      if (response.status == 'READY') {
        service.markHitlProposalStatus(proposal.id, HitlStatus.approved);
        await service.refresh();
      }
      if (!mounted || AuthStateNotifier().currentUser?.id != requestUserId) {
        return;
      }
      service.addChatMessage(
        ChatMessage(
          text: response.reply,
          isUser: false,
          time: DateTime.now(),
          pathBadge: response.path,
          intentTag: response.intent,
          confidence: response.confidence,
          latencyMs: response.latencyMs,
          quickReplies: response.quickReplies,
          status: response.status,
        ),
      );
    } on Exception catch (error) {
      if (!mounted || AuthStateNotifier().currentUser?.id != requestUserId) {
        return;
      }
      service.addChatMessage(
        ChatMessage(
          text: 'Không thể xác nhận thao tác với backend: $error',
          isUser: false,
          time: DateTime.now(),
          pathBadge: 'API error',
          status: 'FAILED',
        ),
      );
    }
  }

  void _handleOfflineFallback(
    String text,
    AppDataService dataService,
    Exception error,
  ) {
    dataService.addChatMessage(
      ChatMessage(
        text: 'Không thể gửi yêu cầu tới backend cho "$text": $error',
        isUser: false,
        time: DateTime.now(),
        pathBadge: 'API error',
        status: 'FAILED',
      ),
    );
  }

  void _scrollToBottom() {
    Future.delayed(const Duration(milliseconds: 100), () {
      if (_scrollController.hasClients) {
        _scrollController.animateTo(
          _scrollController.position.maxScrollExtent,
          duration: const Duration(milliseconds: 300),
          curve: Curves.easeOut,
        );
      }
    });
  }

  Future<void> _toggleVoiceCapture() async {
    if (_isListeningVoice) {
      await _finishVoiceCapture();
    } else {
      await _startVoiceCapture();
    }
  }

  Future<void> _startVoiceCapture({bool pushToTalk = false}) async {
    if (_isListeningVoice || _isFinishingVoice) return;
    try {
      if (!_voiceInitialized) {
        _voiceAvailable = await _voiceService.initialize(
          onStatus: _onVoiceStatus,
          onError: _showVoiceError,
        );
        _voiceInitialized = true;
      }
      if (!_voiceAvailable) {
        _showVoiceError(
          'Nhận dạng giọng nói không khả dụng. Bạn vẫn có thể nhập tin nhắn.',
        );
        return;
      }

      setState(() {
        _isListeningVoice = true;
        _pushToTalkActive = pushToTalk;
        _isFinishingVoice = false;
        _voiceTranscript = '';
        _controller.clear();
      });
      await _voiceService.startListening((transcript) {
        _voiceTranscript = transcript;
        _controller.text = transcript;
        if (mounted) setState(() {});
      });
    } on Exception catch (error) {
      if (mounted) setState(() => _isListeningVoice = false);
      _showVoiceError(
        'Không thể truy cập micro. Hãy kiểm tra quyền hoặc nhập tin nhắn: $error',
      );
    }
  }

  Future<void> _finishVoiceCapture() async {
    if (!_isListeningVoice || _isFinishingVoice) return;
    _isFinishingVoice = true;
    setState(() {
      _isListeningVoice = false;
      _pushToTalkActive = false;
    });
    try {
      await _voiceService.stopListening();
    } on Exception catch (error) {
      _isFinishingVoice = false;
      _showVoiceError('Không thể dừng ghi âm: $error');
      return;
    }

    final transcript = _voiceTranscript.trim();
    if (transcript.isEmpty) {
      _isFinishingVoice = false;
      if (mounted) setState(() {});
      _showVoiceError('Chưa nhận diện được lời nói. Bạn có thể nhập tin nhắn.');
      return;
    }
    _controller.clear();
    if (mounted) setState(() {});
    await _sendMessage(transcript, 'voice');
    _isFinishingVoice = false;
  }

  void _onVoiceStatus(String status) {
    if ((status == 'done' || status == 'notListening') &&
        _isListeningVoice &&
        !_pushToTalkActive) {
      _finishVoiceCapture();
    }
  }

  void _showVoiceError(String message) {
    if (!mounted) return;
    ScaffoldMessenger.maybeOf(context)
      ?..hideCurrentSnackBar()
      ..showSnackBar(SnackBar(content: Text(message)));
  }

  @override
  Widget build(BuildContext context) {
    super.build(context);
    final theme = Theme.of(context);
    final isDark = theme.brightness == Brightness.dark;
    final dataService = AppDataService();

    return Column(
      children: [
        // Assistant guidance
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 10),
          decoration: BoxDecoration(
            color: theme.colorScheme.surface,
            border: Border(
              bottom: BorderSide(color: theme.colorScheme.outline),
            ),
          ),
          child: Wrap(
            spacing: 12,
            runSpacing: 6,
            alignment: WrapAlignment.spaceBetween,
            children: [
              const Row(
                children: [
                  Icon(Icons.bolt_rounded, color: AppColors.primary, size: 16),
                  SizedBox(width: 6),
                  Text(
                    'Trò chuyện tự động',
                    style: TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.bold,
                      color: AppColors.primary,
                    ),
                  ),
                ],
              ),
              Row(
                children: [
                  const Icon(
                    Icons.psychology_rounded,
                    color: AppColors.info,
                    size: 16,
                  ),
                  const SizedBox(width: 6),
                  Text(
                    'Duyệt việc quan trọng',
                    style: TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.w500,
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

        // Quick Prompt Suggestions
        Container(
          height: 44,
          margin: const EdgeInsets.symmetric(vertical: 8),
          child: ListView.separated(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            scrollDirection: Axis.horizontal,
            itemCount: _quickPrompts.length + 1,
            separatorBuilder: (context, index) => const SizedBox(width: 8),
            itemBuilder: (context, index) {
              if (index == 0) {
                return ActionChip(
                  avatar: const Icon(
                    Icons.explore_outlined,
                    size: 16,
                    color: AppColors.primary,
                  ),
                  label: const Text(
                    'Khám phá 100 intent',
                    style: TextStyle(fontSize: 12),
                  ),
                  backgroundColor: isDark
                      ? AppColors.surfaceDark
                      : const Color(0xFFF1F5F9),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(16),
                    side: BorderSide(color: theme.colorScheme.outline),
                  ),
                  onPressed: _showIntentExamples,
                );
              }
              final prompt = _quickPrompts[index - 1];
              return ActionChip(
                label: Text(
                  prompt,
                  style: TextStyle(
                    fontSize: 12,
                    color: isDark
                        ? const Color(0xFFCBD5E1)
                        : const Color(0xFF334155),
                  ),
                ),
                backgroundColor: isDark
                    ? AppColors.surfaceDark
                    : const Color(0xFFF1F5F9),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(16),
                  side: BorderSide(color: theme.colorScheme.outline),
                ),
                onPressed: () => _sendMessage(prompt),
              );
            },
          ),
        ),

        // Messages List
        Expanded(
          child: ListenableBuilder(
            listenable: dataService,
            builder: (context, _) {
              return ListView.builder(
                controller: _scrollController,
                padding: const EdgeInsets.symmetric(
                  horizontal: 16,
                  vertical: 8,
                ),
                itemCount: dataService.messages.length,
                itemBuilder: (context, index) {
                  final msg = dataService.messages[index];
                  return _buildMessageItem(context, msg, dataService);
                },
              );
            },
          ),
        ),

        // Loading indicator
        if (_isLoading)
          Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                const SizedBox(
                  width: 16,
                  height: 16,
                  child: CircularProgressIndicator(
                    strokeWidth: 2,
                    color: AppColors.primary,
                  ),
                ),
                const SizedBox(width: 8),
                Text(
                  'Trợ lý đang xử lý...',
                  style: TextStyle(
                    fontSize: 12,
                    color: isDark ? Colors.grey[400] : Colors.grey[600],
                  ),
                ),
              ],
            ),
          ),

        if (_isListeningVoice && _voiceTranscript.isNotEmpty)
          Padding(
            padding: const EdgeInsets.only(bottom: 6, left: 16, right: 16),
            child: Text(
              _voiceTranscript,
              maxLines: 2,
              overflow: TextOverflow.ellipsis,
              style: TextStyle(
                color: isDark
                    ? const Color(0xFFCBD5E1)
                    : const Color(0xFF475569),
                fontStyle: FontStyle.italic,
              ),
            ),
          ),

        // Bottom Input Bar
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
          decoration: BoxDecoration(
            color: theme.colorScheme.surface,
            border: Border(top: BorderSide(color: theme.colorScheme.outline)),
          ),
          child: SafeArea(
            child: Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: _controller,
                    textInputAction: TextInputAction.send,
                    onSubmitted: (_) => _sendMessage(),
                    decoration: InputDecoration(
                      hintText: 'Nhắn với Onis AI hoặc dùng lệnh thoại...',
                      contentPadding: const EdgeInsets.symmetric(
                        horizontal: 16,
                        vertical: 12,
                      ),
                      suffixIcon: IconButton(
                        icon: const Icon(
                          Icons.send_rounded,
                          color: AppColors.primary,
                          size: 20,
                        ),
                        onPressed: () => _sendMessage(),
                      ),
                    ),
                  ),
                ),
                const SizedBox(width: 10),
                GestureDetector(
                  onTap: _toggleVoiceCapture,
                  onLongPressStart: (_) => _startVoiceCapture(pushToTalk: true),
                  onLongPressEnd: (_) => _finishVoiceCapture(),
                  onLongPressCancel: _finishVoiceCapture,
                  child: Semantics(
                    button: true,
                    label: _isListeningVoice
                        ? 'Dừng ghi âm'
                        : 'Chạm để nói, nhấn giữ để nói nhanh',
                    child: Container(
                      width: 48,
                      height: 48,
                      decoration: BoxDecoration(
                        color: _isListeningVoice
                            ? AppColors.expense
                            : AppColors.primary,
                        shape: BoxShape.circle,
                      ),
                      child: Icon(
                        _isListeningVoice
                            ? Icons.mic_off_rounded
                            : Icons.mic_rounded,
                        color: Colors.white,
                        size: 22,
                      ),
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildMessageItem(
    BuildContext context,
    ChatMessage msg,
    AppDataService service,
  ) {
    final theme = Theme.of(context);
    final isDark = theme.brightness == Brightness.dark;
    final isUser = msg.isUser;
    final badgeText = msg.effectivePathBadge;
    final isFastPath = badgeText?.contains('Fast Path') ?? true;

    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 8),
      child: Column(
        crossAxisAlignment: isUser
            ? CrossAxisAlignment.end
            : CrossAxisAlignment.start,
        children: [
          // Routing / System Tag Pill
          if (!isUser && (badgeText != null || msg.intentTag != null)) ...[
            Wrap(
              spacing: 6,
              runSpacing: 4,
              crossAxisAlignment: WrapCrossAlignment.center,
              children: [
                if (badgeText != null)
                  Container(
                    margin: const EdgeInsets.only(bottom: 4, left: 2),
                    padding: const EdgeInsets.symmetric(
                      horizontal: 8,
                      vertical: 2,
                    ),
                    decoration: BoxDecoration(
                      color: isFastPath
                          ? (isDark
                                ? const Color(0xFF10B981).withAlpha(35)
                                : const Color(0xFFD1FAE5))
                          : (isDark
                                ? const Color(0xFF8B5CF6).withAlpha(35)
                                : const Color(0xFFEDE9FE)),
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(
                        color: isFastPath
                            ? const Color(0xFF10B981)
                            : const Color(0xFF8B5CF6),
                        width: 0.8,
                      ),
                    ),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(
                          isFastPath
                              ? Icons.bolt_rounded
                              : Icons.psychology_rounded,
                          size: 13,
                          color: isFastPath
                              ? const Color(0xFF10B981)
                              : const Color(0xFF8B5CF6),
                        ),
                        const SizedBox(width: 4),
                        Text(
                          msg.latencyMs != null
                              ? '$badgeText (${msg.latencyMs!.toStringAsFixed(1)}ms)'
                              : badgeText,
                          style: TextStyle(
                            fontSize: 10,
                            fontWeight: FontWeight.bold,
                            color: isFastPath
                                ? (isDark
                                      ? const Color(0xFF34D399)
                                      : const Color(0xFF065F46))
                                : (isDark
                                      ? const Color(0xFFA78BFA)
                                      : const Color(0xFF5B21B6)),
                          ),
                        ),
                      ],
                    ),
                  ),

                if (msg.intentTag != null)
                  Container(
                    margin: const EdgeInsets.only(bottom: 4),
                    padding: const EdgeInsets.symmetric(
                      horizontal: 8,
                      vertical: 2,
                    ),
                    decoration: BoxDecoration(
                      color: isDark
                          ? const Color(0xFF1E293B)
                          : const Color(0xFFF1F5F9),
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(
                        color: theme.colorScheme.outline,
                        width: 0.8,
                      ),
                    ),
                    child: Text(
                      msg.confidence != null
                          ? '${msg.intentTag} • ${(msg.confidence! * 100).toStringAsFixed(0)}%'
                          : msg.intentTag!,
                      style: TextStyle(
                        fontSize: 10,
                        color: isDark
                            ? const Color(0xFF94A3B8)
                            : const Color(0xFF475569),
                        fontWeight: FontWeight.w500,
                      ),
                    ),
                  ),

                if (msg.status == 'NEED_CLARIFICATION')
                  Container(
                    margin: const EdgeInsets.only(bottom: 4),
                    padding: const EdgeInsets.symmetric(
                      horizontal: 8,
                      vertical: 2,
                    ),
                    decoration: BoxDecoration(
                      color: AppColors.warning.withAlpha(isDark ? 40 : 25),
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(color: AppColors.warning, width: 0.8),
                    ),
                    child: const Text(
                      'Cần làm rõ',
                      style: TextStyle(
                        fontSize: 10,
                        color: AppColors.warning,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                  ),
              ],
            ),
          ],

          // Text Bubble
          Container(
            constraints: BoxConstraints(
              maxWidth: MediaQuery.of(context).size.width * 0.8,
            ),
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
            decoration: BoxDecoration(
              color: isUser
                  ? AppColors.primary
                  : (isDark ? AppColors.surfaceDark : const Color(0xFFF1F5F9)),
              borderRadius: BorderRadius.only(
                topLeft: const Radius.circular(16),
                topRight: const Radius.circular(16),
                bottomLeft: Radius.circular(isUser ? 16 : 4),
                bottomRight: Radius.circular(isUser ? 4 : 16),
              ),
              border: isUser
                  ? null
                  : Border.all(color: theme.colorScheme.outline),
            ),
            child: Text(
              msg.text,
              style: TextStyle(
                fontSize: 14,
                color: isUser
                    ? Colors.white
                    : (isDark
                          ? const Color(0xFFF1F5F9)
                          : const Color(0xFF0F172A)),
                height: 1.4,
              ),
            ),
          ),

          // Quick Replies
          if (!isUser && msg.quickReplies.isNotEmpty) ...[
            const SizedBox(height: 8),
            Wrap(
              spacing: 6,
              runSpacing: 6,
              children: msg.quickReplies.map((replyText) {
                return ActionChip(
                  avatar: const Icon(
                    Icons.touch_app_rounded,
                    size: 13,
                    color: AppColors.primary,
                  ),
                  label: Text(
                    replyText,
                    style: TextStyle(
                      fontSize: 12,
                      color: isDark
                          ? const Color(0xFFCBD5E1)
                          : const Color(0xFF334155),
                    ),
                  ),
                  backgroundColor: isDark
                      ? const Color(0xFF1E293B)
                      : const Color(0xFFEEF2FF),
                  side: BorderSide(
                    color: isDark
                        ? const Color(0xFF3B82F6)
                        : const Color(0xFF818CF8),
                    width: 0.8,
                  ),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(16),
                  ),
                  onPressed: () => _sendMessage(replyText),
                );
              }).toList(),
            ),
          ],

          // HITL Proposal Interactive Card
          if (msg.hitlProposal != null) ...[
            const SizedBox(height: 10),
            _buildHitlProposalCard(context, msg.hitlProposal!, service),
          ],

          // Timestamp
          Padding(
            padding: const EdgeInsets.only(top: 4, left: 6, right: 6),
            child: Text(
              DateFormat('HH:mm').format(msg.time),
              style: TextStyle(
                fontSize: 10,
                color: isDark
                    ? const Color(0xFF64748B)
                    : const Color(0xFF94A3B8),
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildHitlProposalCard(
    BuildContext context,
    HitlActionProposal proposal,
    AppDataService service,
  ) {
    final theme = Theme.of(context);
    final isDark = theme.brightness == Brightness.dark;
    final isPending = proposal.status == HitlStatus.pending;
    final isApproved = proposal.status == HitlStatus.approved;

    return Container(
      constraints: BoxConstraints(
        maxWidth: MediaQuery.of(context).size.width * 0.85,
      ),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: isDark ? const Color(0xFF1E293B) : const Color(0xFFFFFBEB),
        borderRadius: BorderRadius.circular(14),
        border: Border.all(
          color: isPending
              ? AppColors.warning
              : (isApproved
                    ? AppColors.accent
                    : (isDark
                          ? const Color(0xFF64748B)
                          : const Color(0xFFCBD5E1))),
          width: 1.5,
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(
                isPending
                    ? Icons.gavel_rounded
                    : (isApproved
                          ? Icons.check_circle_rounded
                          : Icons.cancel_rounded),
                size: 18,
                color: isPending
                    ? AppColors.warning
                    : (isApproved ? AppColors.accent : AppColors.expense),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  proposal.title,
                  style: const TextStyle(
                    fontWeight: FontWeight.bold,
                    fontSize: 13,
                  ),
                ),
              ),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                decoration: BoxDecoration(
                  color: isPending
                      ? AppColors.warning.withAlpha(isDark ? 40 : 25)
                      : (isApproved
                            ? AppColors.accent.withAlpha(isDark ? 40 : 25)
                            : AppColors.expense.withAlpha(isDark ? 40 : 25)),
                  borderRadius: BorderRadius.circular(4),
                ),
                child: Text(
                  isPending
                      ? 'Chờ duyệt'
                      : (isApproved ? 'Đã duyệt' : 'Từ chối'),
                  style: TextStyle(
                    fontSize: 10,
                    fontWeight: FontWeight.bold,
                    color: isPending
                        ? AppColors.warning
                        : (isApproved ? AppColors.accent : AppColors.expense),
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Text(
            proposal.details,
            style: TextStyle(
              fontSize: 12,
              color: isDark ? const Color(0xFFCBD5E1) : const Color(0xFF475569),
            ),
          ),
          if (proposal.amount != null) ...[
            const SizedBox(height: 8),
            Text(
              NumberFormat.currency(
                locale: 'vi_VN',
                symbol: '₫',
                decimalDigits: 0,
              ).format(proposal.amount),
              style: const TextStyle(
                fontSize: 16,
                fontWeight: FontWeight.bold,
                color: AppColors.warning,
              ),
            ),
          ],
          if (isPending) ...[
            const SizedBox(height: 12),
            Row(
              mainAxisAlignment: MainAxisAlignment.end,
              children: [
                OutlinedButton(
                  onPressed: () => service.rejectHitlProposal(proposal.id),
                  style: OutlinedButton.styleFrom(
                    foregroundColor: AppColors.expense,
                    side: const BorderSide(color: AppColors.expense),
                    padding: const EdgeInsets.symmetric(
                      horizontal: 14,
                      vertical: 6,
                    ),
                    visualDensity: VisualDensity.compact,
                  ),
                  child: const Text('Từ chối'),
                ),
                const SizedBox(width: 8),
                FilledButton(
                  onPressed: () => _approveProposal(proposal, service),
                  style: FilledButton.styleFrom(
                    backgroundColor: AppColors.accent,
                    padding: const EdgeInsets.symmetric(
                      horizontal: 14,
                      vertical: 6,
                    ),
                    visualDensity: VisualDensity.compact,
                  ),
                  child: const Text('Phê duyệt'),
                ),
              ],
            ),
          ],
        ],
      ),
    );
  }
}
