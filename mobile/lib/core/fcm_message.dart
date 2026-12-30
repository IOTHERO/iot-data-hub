// Normalized fields from an FCM payload (pure helpers — testable without Firebase).

/// Stable id for deduplicating foreground/background handling.
String? fcmDedupeKey(Map<String, String> data, {String? messageId}) {
  final fromData = data['dedupe_key'] ?? data['message_id'];
  if (fromData != null && fromData.isNotEmpty) return fromData;
  if (messageId != null && messageId.isNotEmpty) return messageId;
  return null;
}

String fcmTitle({String? notificationTitle, Map<String, String>? data}) {
  final d = data?['title'];
  if (d != null && d.trim().isNotEmpty) return d.trim();
  if (notificationTitle != null && notificationTitle.trim().isNotEmpty) {
    return notificationTitle.trim();
  }
  return '';
}

String fcmBody({String? notificationBody, Map<String, String>? data}) {
  final d = data?['body'];
  if (d != null && d.trim().isNotEmpty) return d.trim();
  if (notificationBody != null && notificationBody.trim().isNotEmpty) {
    return notificationBody.trim();
  }
  return '';
}

/// When false the system (or our background handler) already surfaced a notification.
bool shouldShowLocalForForeground({required bool hasSystemNotification}) => !hasSystemNotification;