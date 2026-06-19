import 'dart:convert';
import 'dart:developer' as developer;
import 'package:shared_preferences/shared_preferences.dart';
import 'package:ai_interview/services/api_service.dart';

class UserService {
  // ── Get Profile ──────────────────────────────────────────────────
  // GET /auth/me -> flat user object:
  // {id, name, email, experience_level, total_interviews, joined_at}
  static Future<Map<String, dynamic>?> getProfile() async {
    try {
      final response = await ApiService.get('/auth/me');
      if (response.statusCode == 200) {
        final body = jsonDecode(response.body);
        if (body is Map<String, dynamic>) {
          return body;
        }
      }
    } catch (_) {}
    return null;
  }

  // ── Update Profile ───────────────────────────────────────────────
  // PATCH /auth/profile only persists `name` and `experience_level`
  // (one of Junior|Mid|Senior). `fieldOfInterest`/`targetRole` are kept in the
  // signature for caller compatibility but are not stored on the backend user —
  // the desired role is chosen per-session as a JobPosition at interview start.
  static Future<Map<String, dynamic>> updateProfile({
    String? name,
    String? fieldOfInterest,
    String? targetRole,
    String? experienceLevel,
  }) async {
    try {
      final response = await ApiService.patch(
        '/auth/profile',
        body: {
          if (name != null) 'name': name,
          if (experienceLevel != null) 'experience_level': experienceLevel,
        },
      );
      final body = jsonDecode(response.body);
      if (response.statusCode == 200 && body is Map<String, dynamic>) {
        if (name != null && name.isNotEmpty) {
          final prefs = await SharedPreferences.getInstance();
          await prefs.setString('user_name', name);
        }
        // Backend returns the updated user object flat.
        return {'success': true, 'data': body};
      }
      return {
        'success': false,
        'message': (body is Map<String, dynamic>)
            ? (body['message'] ?? 'Failed to update profile')
            : 'Failed to update profile',
      };
    } catch (e) {
      return {'success': false, 'message': 'Connection error: $e'};
    }
  }

  // ── Local profile helpers ────────────────────────────────────────
  static Future<String> getJobField() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString('job_field') ?? 'Not Set';
  }

  static Future<String> getTargetRole() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString('target_role') ?? 'Not Set';
  }

  static Future<int?> getPositionId() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getInt('target_position_id');
  }

  static Future<void> saveJobField(String jobField) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString('job_field', jobField);
  }

  static Future<void> saveTargetRole(String targetRole, {int? positionId}) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString('target_role', targetRole);
    if (positionId != null) {
      await prefs.setInt('target_position_id', positionId);
    }
  }

  /// Maps a target role string to the closest backend JobPosition id.
  /// Defaults to 1 (Junior Backend Developer) when no match exists.
  static int mapRoleToPositionId(String role) {
    const exact = <String, int>{
      'Junior Backend Developer': 1,
      'AI & Computer Vision Engineer': 2,
      'Junior Mobile Developer (Flutter)': 3,
      'Junior Frontend Developer (React)': 4,
      'Graphic Design': 5,
      'UI/UX Designer': 6,
      'Motion Graphic Designer': 7,
      '3D Designer': 8,
      'Petroleum Engineer': 9,
      'Civil Engineer': 10,
      'Electrical Engineer': 11,
      'Mechanical Engineer': 12,
      'Marketing Specialist': 13,
      'Digital Marketing': 14,
      'Business Analyst': 15,
      'HR Specialist': 16,
    };
    final match = exact[role];
    if (match != null) return match;

    const keywords = <String, int>{
      'backend': 1, 'software engineer': 1, 'developer': 1,
      'ai': 2, 'computer vision': 2,
      'mobile': 3, 'flutter': 3,
      'frontend': 4, 'react': 4,
      'graphic design': 5, 'graphic': 5,
      'ui/ux': 6, 'ui ux': 6, 'ux': 6,
      'motion graphic': 7, 'motion': 7,
      '3d': 8, '3d designer': 8,
      'petroleum': 9,
      'civil': 10,
      'electrical': 11,
      'mechanical': 12,
      'marketing specialist': 13,
      'digital marketing': 14, 'digital': 14,
      'business analyst': 15, 'analyst': 15,
      'hr': 16, 'human resources': 16,
    };
    final r = role.toLowerCase();
    for (final e in keywords.entries) {
      if (r.contains(e.key)) return e.value;
    }
    return 1;
  }

  /// Validates the stored [target_position_id] matches the user's [job_field].
  ///
  /// Domain ranges:
  ///   Technology → ids 1–4, Design → ids 5–8,
  ///   Engineering → ids 9–12, Marketing → ids 13–16
  ///
  /// If a mismatch is detected the position ID is re-resolved from the stored
  /// [target_role] and written back to SharedPreferences.
  static Future<int> validatePositionDomain() async {
    final prefs = await SharedPreferences.getInstance();
    final jobField = prefs.getString('job_field') ?? '';
    final role = prefs.getString('target_role') ?? '';
    final storedId = prefs.getInt('target_position_id');

    if (jobField.isEmpty || role.isEmpty) {
      final fallback = mapRoleToPositionId(role);
      if (storedId != fallback) {
        await prefs.setInt('target_position_id', fallback);
      }
      return fallback;
    }

    final expectedRange = _domainRange(jobField);
    if (expectedRange == null) {
      return storedId ?? 1;
    }

    if (storedId != null && _inRange(storedId, expectedRange)) {
      return storedId;
    }

    final corrected = mapRoleToPositionId(role);
    developer.log(
      'Domain mismatch: jobField=$jobField, storedId=$storedId, '
      'expected=${expectedRange.start}-${expectedRange.end}, corrected=$corrected',
      name: 'UserService.validatePositionDomain',
    );
    if (storedId != corrected) {
      await prefs.setInt('target_position_id', corrected);
    }
    return corrected;
  }

  static ({int start, int end})? _domainRange(String field) {
    switch (field) {
      case 'Technology':  return (start: 1, end: 4);
      case 'Design':      return (start: 5, end: 8);
      case 'Engineering': return (start: 9, end: 12);
      case 'Marketing':   return (start: 13, end: 16);
      default:            return null;
    }
  }

  static bool _inRange(int id, ({int start, int end}) range) =>
      id >= range.start && id <= range.end;

  // ── Setup Profile (After Registration) ───────────────────────────
  // There is no dedicated backend endpoint. The only persistable profile field
  // here is `experience_level` (+ name). The job field / target role are kept
  // locally so the interview setup screen can pre-select a matching JobPosition.
  static Future<Map<String, dynamic>> setupProfile({
    required String jobField,
    required String experienceLevel,
    required String targetRole,
    String? name,
    String? skills,
  }) async {
    final prefs = await SharedPreferences.getInstance();
    final positionId = mapRoleToPositionId(targetRole);
    await prefs.setString('job_field', jobField);
    await prefs.setString('target_role', targetRole);
    await prefs.setInt('target_position_id', positionId);

    return updateProfile(
      name: name,
      experienceLevel: experienceLevel,
    );
  }
}
