import 'package:flutter_tts/flutter_tts.dart';
import 'package:speech_to_text/speech_to_text.dart';

class VoiceChatService {
  final SpeechToText _speech = SpeechToText();
  final FlutterTts _tts = FlutterTts();
  bool _initialized = false;
  bool _available = false;

  bool get isListening => _speech.isListening;

  Future<bool> initialize({
    required void Function(String status) onStatus,
    required void Function(String error) onError,
  }) async {
    if (_initialized) return _available;

    _available = await _speech.initialize(
      onStatus: onStatus,
      onError: (error) => onError(error.errorMsg),
    );
    _initialized = true;
    if (_available) {
      await _tts.setLanguage('vi-VN');
      await _tts.setSpeechRate(0.48);
    }
    return _available;
  }

  Future<void> startListening(void Function(String transcript) onResult) async {
    await _speech.listen(
      onResult: (result) => onResult(result.recognizedWords),
      listenOptions: SpeechListenOptions(
        localeId: 'vi_VN',
        listenFor: const Duration(seconds: 30),
        pauseFor: const Duration(seconds: 4),
      ),
    );
  }

  Future<void> stopListening() => _speech.stop();

  Future<void> speak(String reply) async {
    final narration = voiceTextForReply(reply);
    if (narration.isNotEmpty) {
      await _tts.speak(narration);
    }
  }

  Future<void> stopSpeaking() => _tts.stop();
}

String voiceTextForReply(String reply) {
  final normalized = reply
      .replaceAll(RegExp(r'[*_`#]'), '')
      .replaceAll(RegExp(r'^[ \t]*(?:[-•]|\d+[.)])[ \t]*', multiLine: true), '')
      .replaceAllMapped(RegExp(r'([.!?])\s*\n+\s*'), (match) => '${match[1]} ')
      .replaceAll(RegExp(r'\s*\n+\s*'), '. ')
      .replaceAll(RegExp(r':\s*\.\s*'), ': ')
      .trim();
  if (normalized.isEmpty) return '';

  final sentences = <String>[];
  var sentenceStart = 0;
  for (var index = 0; index < normalized.length; index++) {
    final punctuation = normalized[index];
    if (punctuation != '.' && punctuation != '!' && punctuation != '?') {
      continue;
    }

    final isDecimalPoint =
        punctuation == '.' &&
        index > 0 &&
        index + 1 < normalized.length &&
        _isDigit(normalized[index - 1]) &&
        _isDigit(normalized[index + 1]);
    if (isDecimalPoint) continue;

    final isLastPunctuation =
        index + 1 == normalized.length ||
        !'.!?'.contains(normalized[index + 1]);
    final isSentenceEnd =
        index + 1 == normalized.length ||
        RegExp(r'\s').hasMatch(normalized[index + 1]);
    if (isLastPunctuation && isSentenceEnd) {
      final sentence = normalized.substring(sentenceStart, index + 1).trim();
      if (sentence.isNotEmpty) sentences.add(sentence);
      sentenceStart = index + 1;
    }
  }

  final remaining = normalized.substring(sentenceStart).trim();
  if (remaining.isNotEmpty) sentences.add(remaining);
  return sentences.take(2).join(' ').trim();
}

bool _isDigit(String character) =>
    character.codeUnitAt(0) >= 48 && character.codeUnitAt(0) <= 57;
