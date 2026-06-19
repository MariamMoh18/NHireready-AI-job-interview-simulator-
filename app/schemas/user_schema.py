from marshmallow import Schema, fields, validate, pre_load


class UserSchema(Schema):
    id = fields.Int(dump_only=True)
    name = fields.Str(required=True)
    email = fields.Email(required=True)
    experience_level = fields.Str(dump_only=True)
    total_interviews = fields.Int(dump_only=True)
    joined_at = fields.Str(dump_only=True)


class UserRegisterSchema(Schema):
    name = fields.Str(required=True, validate=validate.Length(min=2))
    email = fields.Email(required=True)
    password = fields.Str(
        required=True,
        load_only=True,
        validate=validate.Length(min=8)
    )

    @pre_load
    def normalize_email(self, data, **kwargs):
        if data.get("email"):
            data["email"] = data["email"].strip().lower()
        return data


class UserLoginSchema(Schema):
    email = fields.Email(required=True)
    password = fields.Str(required=True, load_only=True)

    @pre_load
    def normalize_email(self, data, **kwargs):
        if data.get("email"):
            data["email"] = data["email"].strip().lower()
        return data


class UserLoginResponseSchema(Schema):
    access_token = fields.Str(dump_only=True)
    user = fields.Nested(UserSchema, dump_only=True)


class UserUpdateSchema(Schema):
    name = fields.Str()
    experience_level = fields.Str(
        validate=validate.OneOf(["Junior", "Mid", "Senior"])
    )