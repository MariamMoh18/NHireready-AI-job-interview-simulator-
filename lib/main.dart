import 'package:flutter/material.dart';
import 'package:ai_interview/config/app_routes.dart';
import 'package:ai_interview/services/api_service.dart';
import 'package:ai_interview/styles/app_colors.dart';
import 'package:ai_interview/styles/app_text.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  ApiService.loadSavedUrl();
  runApp(const MyApp());
}

class _NoAnimationBuilder extends PageTransitionsBuilder {
  const _NoAnimationBuilder();

  @override
  Widget buildTransitions<T>(
    PageRoute<T> route,
    BuildContext context,
    Animation<double> animation,
    Animation<double> secondaryAnimation,
    Widget child,
  ) =>
      child;
}

class MyApp extends StatelessWidget {
  const MyApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      navigatorKey: AppRoutes.navigatorKey,
      theme: ThemeData(
        fontFamily: 'Urbanist',
        scaffoldBackgroundColor: AppColors.background,
        brightness: Brightness.dark,
        pageTransitionsTheme: const PageTransitionsTheme(
          builders: {
            TargetPlatform.android: _NoAnimationBuilder(),
            TargetPlatform.iOS: _NoAnimationBuilder(),
            TargetPlatform.windows: _NoAnimationBuilder(),
          },
        ),
        extensions: [
          const AppTextTheme.fallback(),
        ],
      ),
      initialRoute: '/',
      routes: AppRoutes.pages,
    );
  }
}
