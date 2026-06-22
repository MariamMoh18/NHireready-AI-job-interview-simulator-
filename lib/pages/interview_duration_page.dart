import 'package:flutter/material.dart';
import 'package:ai_interview/pages/camera/camera_access_page.dart';
import 'package:ai_interview/services/user_service.dart';
import 'package:ai_interview/widgets/interview_progress_bar.dart';

class InterviewDurationPage extends StatefulWidget {
  const InterviewDurationPage({super.key});

  @override
  State<InterviewDurationPage> createState() => _InterviewDurationPageState();
}

class _InterviewDurationPageState extends State<InterviewDurationPage> {
  String? _selectedSession;
  String _targetRole = '';

  @override
  void initState() {
    super.initState();
    _loadTargetRole();
  }

  Future<void> _loadTargetRole() async {
    final role = await UserService.getTargetRole();
    if (mounted) {
      setState(() => _targetRole = role != 'Not Set' ? role : '');
    }
  }

  /// Resolves the backend [JobPosition.id] for the user's saved target role.
  ///
  /// Priority order:
  ///   1. Stored [target_position_id] in SharedPreferences (set during profile save).
  ///   2. [UserService.mapRoleToPositionId] as a computed fallback.
  Future<int> _resolvePositionId() async {
    final stored = await UserService.getPositionId();
    if (stored != null) return stored;

    final role = await UserService.getTargetRole();
    if (role.isNotEmpty && role != 'Not Set') {
      return UserService.mapRoleToPositionId(role);
    }

    return 1;
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF3F4F6),
      body: SafeArea(
        child: Column(
          children: [
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 20),
              child: _buildAppBar(context),
            ),
            Expanded(
              child: SingleChildScrollView(
                padding: const EdgeInsets.symmetric(
                  horizontal: 20,
                  vertical: 16,
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    _buildProgressBar(),
                    const SizedBox(height: 24),
                    if (_targetRole.isNotEmpty) ...[
                      _buildTargetPosition(),
                      const SizedBox(height: 24),
                    ],
                    _buildTitleSection(),
                    const SizedBox(height: 24),
                    _buildSessionCard(
                      title: 'Quick',
                      questions: '3-5 Questions',
                      description: 'Perfect for a quick warmup',
                      duration: '10 min',
                      value: 'quick',
                    ),
                    const SizedBox(height: 16),
                    _buildSessionCard(
                      title: 'Standard',
                      questions: '6-10 Questions',
                      description: 'Recommended practice session',
                      duration: '15 min',
                      value: 'standard',
                    ),
                    const SizedBox(height: 16),
                    _buildSessionCard(
                      title: 'Full',
                      questions: '11-15 Questions',
                      description: 'Comprehensive interview simulation',
                      duration: '30 min',
                      value: 'full',
                    ),
                    const SizedBox(height: 40),
                  ],
                ),
              ),
            ),
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 16),
              child: _buildNextButton(context),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildAppBar(BuildContext context) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      children: [
        // Back button
        Container(
          width: 40,
          height: 40,
          decoration: const BoxDecoration(
            color: Colors.white,
            shape: BoxShape.circle,
          ),
          child: IconButton(
            icon: const Icon(
              Icons.arrow_back_ios_new,
              size: 18,
              color: Colors.black54,
            ),
            padding: EdgeInsets.zero,
            onPressed: () {
              Navigator.pop(context);
            },
          ),
        ),
        // Settings button
        Container(
          width: 40,
          height: 40,
          decoration: const BoxDecoration(
            color: Colors.white,
            shape: BoxShape.circle,
          ),
          child: IconButton(
            icon: const Icon(Icons.settings_outlined,
                size: 18, color: Color(0xFF4B5563)),
            padding: EdgeInsets.zero,
            onPressed: () {
              Navigator.pushNamed(context, '/settings');
            },
          ),
        ),
      ],
    );
  }

  Widget _buildTargetPosition() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: const Color(0xFFE5E7EB)),
      ),
      child: Row(
        children: [
          Container(
            width: 36,
            height: 36,
            decoration: BoxDecoration(
              color: const Color(0xFF1E83FF).withOpacity(0.1),
              borderRadius: BorderRadius.circular(8),
            ),
            child: const Icon(
              Icons.work_outline,
              color: Color(0xFF1E83FF),
              size: 20,
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Target Position',
                  style: TextStyle(
                    fontSize: 12,
                    fontWeight: FontWeight.w500,
                    fontFamily: 'Inter',
                    color: Color(0xFF9CA3AF),
                    height: 1,
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  _targetRole,
                  style: const TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.w600,
                    fontFamily: 'Poppins',
                    color: Color(0xFF374151),
                    height: 1.125,
                  ),
                ),
              ],
            ),
          ),
          InkWell(
            borderRadius: BorderRadius.circular(8),
            onTap: _editTargetPosition,
            child: Container(
              padding: const EdgeInsets.all(8),
              decoration: BoxDecoration(
                color: const Color(0xFF1E83FF).withOpacity(0.1),
                borderRadius: BorderRadius.circular(8),
              ),
              child: const Icon(
                Icons.edit_outlined,
                size: 18,
                color: Color(0xFF1E83FF),
              ),
            ),
          ),
        ],
      ),
    );
  }

  Future<void> _editTargetPosition() async {
    final currentField = await UserService.getJobField();
    final currentRole = await UserService.getTargetRole();
    if (!mounted) return;

    final _jobFields = ['Technology', 'Design', 'Engineering', 'Marketing'];
    const _targetPositionsMap = <String, List<String>>{
      'Technology': [
        'Backend Developer',
        'AI & Computer Vision Engineer',
        'Mobile Developer (Flutter)',
        'Frontend Developer (React)',
      ],
      'Design': [
        'Graphic Design',
        'UI/UX Designer',
        'Motion Graphic Designer',
        '3D Designer',
      ],
      'Engineering': [
        'Petroleum Engineer',
        'Civil Engineer',
        'Electrical Engineer',
        'Mechanical Engineer',
      ],
      'Marketing': [
        'Marketing Specialist',
        'Digital Marketing',
        'Business Analyst',
        'HR Specialist',
      ],
    };

    String? selectedField = currentField != 'Not Set' ? currentField : null;
    String? selectedRole = currentRole != 'Not Set' ? currentRole : null;

    // Validate stored values still exist in the current options
    if (selectedField != null && !_jobFields.contains(selectedField)) {
      selectedField = null;
    }
    if (selectedRole != null) {
      final validRoles = selectedField != null
          ? _targetPositionsMap[selectedField]!
          : <String>[];
      if (!validRoles.contains(selectedRole)) {
        selectedRole = null;
      }
    }

    await showDialog(
      context: context,
      builder: (ctx) {
        return StatefulBuilder(
          builder: (context, setDialogState) {
            return Dialog(
              backgroundColor: Colors.white,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(20),
              ),
              insetPadding: const EdgeInsets.symmetric(horizontal: 24),
              child: Padding(
                padding: const EdgeInsets.fromLTRB(24, 28, 24, 20),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text(
                      'Edit Target Position',
                      style: TextStyle(
                        fontSize: 20,
                        fontWeight: FontWeight.w700,
                        fontFamily: 'Poppins',
                        color: Color(0xFF374151),
                      ),
                    ),
                    const SizedBox(height: 24),
                    // Job Field Dropdown
                    _buildDialogDropdown(
                      label: 'Job',
                      value: selectedField,
                      items: _jobFields,
                      hint: 'Select Job field',
                      onChanged: (v) {
                        setDialogState(() {
                          selectedField = v;
                          selectedRole = null;
                        });
                      },
                    ),
                    const SizedBox(height: 16),
                    // Target Position Dropdown
                    _buildDialogDropdown(
                      label: 'Target Position',
                      value: selectedRole,
                      items: selectedField != null
                          ? _targetPositionsMap[selectedField]!
                          : <String>[],
                      hint: 'Select Target Position',
                      onChanged: (v) {
                        setDialogState(() => selectedRole = v);
                      },
                    ),
                    const SizedBox(height: 28),
                    // Actions
                    Row(
                      children: [
                        Expanded(
                          child: OutlinedButton(
                            onPressed: () => Navigator.pop(ctx),
                            style: OutlinedButton.styleFrom(
                              foregroundColor: const Color(0xFF6B7280),
                              side: const BorderSide(color: Color(0xFFD1D5DB)),
                              shape: RoundedRectangleBorder(
                                borderRadius: BorderRadius.circular(100),
                              ),
                              padding: const EdgeInsets.symmetric(vertical: 14),
                            ),
                            child: const Text(
                              'Cancel',
                              style: TextStyle(
                                fontSize: 16,
                                fontWeight: FontWeight.w500,
                                fontFamily: 'Inter',
                              ),
                            ),
                          ),
                        ),
                        const SizedBox(width: 12),
                        Expanded(
                          child: Container(
                            decoration: BoxDecoration(
                              borderRadius: BorderRadius.circular(100),
                              gradient: const LinearGradient(
                                colors: [
                                  Color(0xFF1E83FF),
                                  Color(0xFF0066CC),
                                ],
                                begin: Alignment.centerLeft,
                                end: Alignment.centerRight,
                              ),
                            ),
                            child: ElevatedButton(
                              onPressed: selectedRole != null
                                  ? () async {
                                      await UserService.saveJobField(
                                          selectedField!);
                                      final posId =
                                          UserService.mapRoleToPositionId(
                                              selectedRole!);
                                      await UserService.saveTargetRole(
                                          selectedRole!,
                                          positionId: posId);
                                      if (ctx.mounted) Navigator.pop(ctx);
                                      _loadTargetRole();
                                    }
                                  : null,
                              style: ElevatedButton.styleFrom(
                                backgroundColor: Colors.transparent,
                                shadowColor: Colors.transparent,
                                disabledBackgroundColor:
                                    const Color(0xFFD1D5DB),
                                shape: RoundedRectangleBorder(
                                  borderRadius: BorderRadius.circular(100),
                                ),
                                padding:
                                    const EdgeInsets.symmetric(vertical: 14),
                              ),
                              child: const Text(
                                'Save',
                                style: TextStyle(
                                  fontSize: 16,
                                  fontWeight: FontWeight.w600,
                                  color: Colors.white,
                                ),
                              ),
                            ),
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            );
          },
        );
      },
    );

    if (mounted) {
      setState(() {});
    }
  }

  Widget _buildDialogDropdown({
    required String label,
    required String? value,
    required List<String> items,
    required String hint,
    required ValueChanged<String> onChanged,
  }) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          label,
          style: const TextStyle(
            fontSize: 14,
            fontWeight: FontWeight.w500,
            fontFamily: 'Inter',
            color: Color(0xFF374151),
          ),
        ),
        const SizedBox(height: 8),
        DropdownButtonFormField<String>(
          value: value,
          decoration: InputDecoration(
            filled: true,
            fillColor: const Color(0xFFF3F4F6),
            contentPadding:
                const EdgeInsets.symmetric(horizontal: 20, vertical: 16),
            border: OutlineInputBorder(
              borderRadius: BorderRadius.circular(100),
              borderSide: BorderSide.none,
            ),
            hintText: hint,
            hintStyle: const TextStyle(
              color: Color(0xFF9CA3AF),
              fontSize: 14,
              fontFamily: 'Inter',
            ),
          ),
          style: const TextStyle(
            color: Color(0xFF374151),
            fontSize: 14,
            fontFamily: 'Inter',
            fontWeight: FontWeight.w500,
          ),
          icon: const Icon(Icons.keyboard_arrow_down, color: Color(0xFF6B7280)),
          dropdownColor: Colors.white,
          borderRadius: BorderRadius.circular(12),
          items: items.map((item) {
            return DropdownMenuItem(
              value: item,
              child: Text(item),
            );
          }).toList(),
          onChanged: items.isNotEmpty ? (v) => onChanged(v!) : null,
        ),
      ],
    );
  }

  Widget _buildProgressBar() {
    return const InterviewProgressBar(fraction: 0.5);
  }

  Widget _buildTitleSection() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text(
          'Choose Session Length',
          style: TextStyle(
            fontSize: 28,
            fontWeight: FontWeight.bold,
            color: Colors.black,
          ),
        ),
        const SizedBox(height: 8),
        const Text(
          'Select how long you\'d like to practice',
          style: TextStyle(fontSize: 14, color: Colors.grey),
        ),
      ],
    );
  }

  Widget _buildSessionCard({
    required String title,
    required String questions,
    required String description,
    required String duration,
    required String value,
  }) {
    final isSelected = _selectedSession == value;
    return InkWell(
      onTap: () {
        setState(() {
          if (_selectedSession == value) {
            _selectedSession = null;
          } else {
            _selectedSession = value;
          }
        });
      },
      child: Container(
        padding: const EdgeInsets.all(20),
        decoration: BoxDecoration(
          color: isSelected ? null : Colors.white,
          gradient: isSelected
              ? const LinearGradient(
                  colors: [Color(0xFF83C8FF), Color(0xFF1E83FF)],
                  begin: Alignment.topCenter,
                  end: Alignment.bottomCenter,
                )
              : null,
          borderRadius: BorderRadius.circular(24),
          boxShadow: [
            BoxShadow(
              color: Colors.black.withOpacity(0.03),
              blurRadius: 20,
              offset: const Offset(0, 10),
            ),
          ],
        ),
        child: Row(
          children: [
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    title,
                    style: TextStyle(
                      fontSize: 20,
                      fontWeight: FontWeight.bold,
                      color:
                          isSelected ? Colors.white : const Color(0xFF90CAF9),
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    questions,
                    style: TextStyle(
                      fontSize: 14,
                      fontWeight: FontWeight.w700,
                      fontFamily: 'Inter',
                      height: 1.0,
                      color: isSelected ? Colors.white : Colors.black87,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    description,
                    style: TextStyle(
                      fontSize: 14,
                      fontWeight: FontWeight.w700,
                      fontFamily: 'Inter',
                      height: 1.0,
                      color: isSelected
                          ? Colors.white.withOpacity(0.9)
                          : Colors.grey,
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(width: 12),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
              decoration: BoxDecoration(
                color:
                    isSelected ? Colors.white.withOpacity(0.2) : Colors.white,
                borderRadius: BorderRadius.circular(20),
                border: Border.all(
                  color: isSelected ? Colors.white : const Color(0xFF90CAF9),
                  width: 1.5,
                ),
              ),
              child: Text(
                duration,
                style: TextStyle(
                  fontSize: 14,
                  fontWeight: FontWeight.w600,
                  color: isSelected ? Colors.white : const Color(0xFF90CAF9),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  int _maxQuestionsForSelectedSession() {
    switch (_selectedSession) {
      case 'quick':
        return 5;
      case 'full':
        return 15;
      case 'standard':
      default:
        return 10;
    }
  }

  Future<void> _handleNext() async {
    final positionId = await UserService.validatePositionDomain();
    if (!mounted) return;
    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (context) => CameraAccessPage(
          sessionLength: _selectedSession!,
          positionId: positionId,
          maxQuestions: _maxQuestionsForSelectedSession(),
        ),
      ),
    );
  }

  Widget _buildNextButton(BuildContext context) {
    final isEnabled = _selectedSession != null;
    final buttonColor = isEnabled ? const Color(0xFF1E83FF) : Colors.grey[600]!;

    return Container(
      width: double.infinity,
      height: 56,
      decoration: BoxDecoration(
        gradient: isEnabled
            ? const LinearGradient(
                colors: [Color(0xFF1E83FF), Color(0xFF1976D2)],
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
              )
            : null,
        color: isEnabled ? null : buttonColor,
        borderRadius: BorderRadius.circular(30),
      ),
      child: ElevatedButton(
        onPressed: isEnabled ? _handleNext : null,
        style: ElevatedButton.styleFrom(
          backgroundColor: Colors.transparent,
          shadowColor: Colors.transparent,
          disabledBackgroundColor: Colors.transparent,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(30),
          ),
        ),
        child: const Text(
          'Next',
          style: TextStyle(
            color: Colors.white,
            fontSize: 18,
            fontWeight: FontWeight.w600,
          ),
        ),
      ),
    );
  }
}
