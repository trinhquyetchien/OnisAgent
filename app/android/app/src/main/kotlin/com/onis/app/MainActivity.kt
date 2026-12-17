package com.onis.app

import android.content.ActivityNotFoundException
import android.content.Intent
import android.provider.AlarmClock
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

class MainActivity : FlutterActivity() {
    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, "onis/alarm")
            .setMethodCallHandler { call, result ->
                if (call.method == "showAlarms") {
                    try {
                        startActivity(Intent(AlarmClock.ACTION_SHOW_ALARMS))
                        result.success(true)
                    } catch (error: ActivityNotFoundException) {
                        result.error("clock_unavailable", "Không tìm thấy ứng dụng Đồng hồ.", null)
                    }
                    return@setMethodCallHandler
                }
                if (call.method != "setAlarm") {
                    result.notImplemented()
                    return@setMethodCallHandler
                }
                val label = call.argument<String>("label") ?: "Báo thức Onis"
                val duration = call.argument<Int>("durationMinutes")
                val hour = call.argument<Int>("hour")
                val minute = call.argument<Int>("minute") ?: 0
                val intent = if (duration != null && duration in 1..1440) {
                    Intent(AlarmClock.ACTION_SET_TIMER).apply {
                        putExtra(AlarmClock.EXTRA_LENGTH, duration * 60)
                        putExtra(AlarmClock.EXTRA_MESSAGE, label)
                        putExtra(AlarmClock.EXTRA_SKIP_UI, true)
                    }
                } else if (hour != null && hour in 0..23 && minute in 0..59) {
                    Intent(AlarmClock.ACTION_SET_ALARM).apply {
                        putExtra(AlarmClock.EXTRA_HOUR, hour)
                        putExtra(AlarmClock.EXTRA_MINUTES, minute)
                        putExtra(AlarmClock.EXTRA_MESSAGE, label)
                        putExtra(AlarmClock.EXTRA_SKIP_UI, true)
                    }
                } else {
                    result.error("invalid_alarm", "Giờ hoặc khoảng chờ không hợp lệ.", null)
                    return@setMethodCallHandler
                }
                try {
                    startActivity(intent)
                    result.success(true)
                } catch (error: ActivityNotFoundException) {
                    result.error("clock_unavailable", "Không tìm thấy ứng dụng Đồng hồ hỗ trợ báo thức.", null)
                }
            }
    }
}
