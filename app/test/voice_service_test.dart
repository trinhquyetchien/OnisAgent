import 'package:app/services/voice_service.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('voice narration keeps currency decimals and only two sentences', () {
    final narration = voiceTextForReply(
      'Đã ghi 35.000đ cho cà phê. Số dư còn 100.000đ. Chi tiết giao dịch ở đây.',
    );

    expect(narration, 'Đã ghi 35.000đ cho cà phê. Số dư còn 100.000đ.');
  });

  test('voice narration removes markdown and reads list items concisely', () {
    final narration = voiceTextForReply(
      '**Kế hoạch:**\n- Đã chuẩn bị vé.\n- Đã đặt phòng.\n- Còn thiếu hành lý.',
    );

    expect(narration, 'Kế hoạch: Đã chuẩn bị vé. Đã đặt phòng.');
  });
}
