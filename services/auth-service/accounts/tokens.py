from rest_framework_simplejwt.tokens import RefreshToken

KEY_ID = "auth-rsa-1"


def create_token_pair(user):
    refresh = RefreshToken.for_user(user)
    refresh["role"] = user.role
    refresh["email"] = user.email
    refresh["first_name"] = user.first_name
    refresh["last_name"] = user.last_name
    refresh["permissions"] = ["users:list"] if user.role == user.Role.ADMIN else []
    return str(refresh.access_token), str(refresh)


def decode_refresh_token(token):
    return RefreshToken(token)
