import 'package:flutter/services.dart';

class AlarmService {
  static const _channel = MethodChannel('onis/alarm');

  Future<void> setAlarm({
    int? hour,
    int? minute,
    int? durationMinutes,
    String label = 'Báo thức Onis',
  }) async {
    await _channel.invokeMethod<bool>('setAlarm', {
      'hour': hour,
      'minute': minute,
      'durationMinutes': durationMinutes,
      'label': label,
    });
  }

  Future<void> showAlarms() async {
    await _channel.invokeMethod<bool>('showAlarms');
  }
}
