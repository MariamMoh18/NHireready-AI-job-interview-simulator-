import logging
from flask.views import MethodView
from flask_smorest import Blueprint, abort
from flask_jwt_extended import (
    create_access_token, 
    jwt_required, 
    get_jwt_identity, 
    get_jwt
)
from werkzeug.security import check_password_hash
from ..models import db, User, TokenBlocklist, InterviewSession
from ..schemas import (
    UserSchema, 
    UserRegisterSchema, 
    UserLoginSchema, 
    UserLoginResponseSchema,
    UserUpdateSchema
)
from sqlalchemy import func
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

auth_bp = Blueprint(
    "auth", 
    __name__, 
    url_prefix="/auth",
    description="Authentication operations"
)


# ==========================================
# REGISTER ENDPOINT
# ==========================================

@auth_bp.route("/register", methods=["POST"])
class UserRegister(MethodView):
    @auth_bp.arguments(UserRegisterSchema)
    @auth_bp.response(201, UserSchema)
    def post(self, user_data):
        email = user_data["email"].strip().lower()

        # Check if user already exists
        if User.query.filter_by(email=email).first():
            abort(409, message="A user with that email already exists.")

        # Password validation happens in schema with @validate decorator
        raw_password = user_data.get("password")
        if not raw_password:
            abort(400, message="Password is required.")

        user = User(
            name=user_data["name"].strip(),
            email=email
        )

        user.set_password(raw_password)

        try:
            db.session.add(user)
            db.session.commit()
            logger.info(f"User registered successfully: {email}")
        except Exception as e:
            db.session.rollback()
            logger.error(f"Registration failed for {email}: {str(e)}")
            abort(500, message="Registration failed. Please try again.")

        return user


# ==========================================
# LOGIN ENDPOINT
# ==========================================

@auth_bp.route("/login", methods=["POST"])
class Login(MethodView):
    @auth_bp.arguments(UserLoginSchema)
    @auth_bp.response(200, UserLoginResponseSchema)
    def post(self, credentials):
        email = credentials["email"]
        password = credentials["password"]

        user = User.query.filter_by(email=email).first()

        if not user or not check_password_hash(user.password_hash, password):
            logger.warning(f"Failed login attempt for: {email}")
            abort(401, message="Invalid credentials")

        try:
            # FIX: Convert identity to string
            access_token = create_access_token(identity=str(user.id))
            logger.info(f"User logged in successfully: {email}")
            
            return {
                "access_token": access_token,
                "user": user
            }
        except Exception as e:
            logger.error(f"Login token creation failed for {email}: {str(e)}")
            abort(500, message="Login failed. Please try again.")

# ==========================================
# LOGOUT ENDPOINT
# ==========================================

@auth_bp.route("/logout", methods=["POST"])
class UserLogout(MethodView):

    @jwt_required()
    def post(self):
       
        jti = get_jwt().get("jti")

        if not jti:
            abort(400, message="Invalid token.")

        try:
            # Check if already logged out
            existing = TokenBlocklist.query.filter_by(jti=jti).first()
            if existing:
                return {"message": "Already logged out"}, 200

            # Add token to blacklist
            blocked_token = TokenBlocklist(
                jti=jti,
                created_at=datetime.now(timezone.utc)
            )

            db.session.add(blocked_token)
            db.session.commit()
            
            user_id = get_jwt_identity()
            logger.info(f"User {user_id} logged out successfully")

            return {"message": "Successfully logged out"}, 200

        except Exception as e:
            db.session.rollback()
            logger.error(f"Logout failed: {str(e)}")
            abort(500, message="Logout failed.")


# ==========================================
# PROFILE ENDPOINTS
# ==========================================

@auth_bp.route("/profile", methods=["PATCH"])
class UserProfile(MethodView):

    @jwt_required()
    @auth_bp.response(200, UserSchema)
    @auth_bp.arguments(UserUpdateSchema)
    def patch(self, update_data):
        
        current_user_id = get_jwt_identity()
        user = db.session.get(User, int(current_user_id))

        if not user:
            abort(404, message="User not found.")

        allowed_fields = {"name", "experience_level"}

        for key, value in update_data.items():
            if key in allowed_fields and value is not None:
                setattr(user, key, value)

        try:
            db.session.commit()
            logger.info(f"User {current_user_id} profile updated")
        except Exception as e:
            db.session.rollback()
            logger.error(f"Profile update failed for user {current_user_id}: {str(e)}")
            abort(500, message="Update failed.")

        return user


@auth_bp.route("/me", methods=["GET"])
class AuthMe(MethodView):
    @jwt_required()
    @auth_bp.response(200, UserSchema)
    def get(self):
        user_id = get_jwt_identity()  # Already a string from JWT
        user = db.session.get(User, int(user_id))  # Convert to int for query
        
        if not user:
            abort(404, message="User not found.")

        try:
            completed_interviews = (
                db.session.query(func.count(InterviewSession.id))
                .filter(
                    InterviewSession.user_id == user.id,
                    InterviewSession.status == "completed"
                )
                .scalar() or 0
            )

            return {
                "id": user.id,
                "name": user.name,
                "email": user.email,
                "experience_level": user.experience_level,
                "total_interviews": completed_interviews,
                "joined_at": user.created_at.strftime("%Y-%m-%d"),
            }, 200

        except Exception as e:
            logger.error(f"Failed to fetch user profile for {user_id}: {str(e)}")
            abort(500, message="Failed to fetch user information.")
