import base64
import hashlib
import hmac
import os
import secrets
import time
import uuid
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from argon2 import PasswordHasher as Argon2Hasher
from argon2.exceptions import VerifyMismatchError
from .. import models, schemas

# Without RESET_SECRET a random key is used, so reset links stop working on restart.
RESET_SECRET = (os.environ.get("RESET_SECRET") or secrets.token_hex(32)).encode()

class PasswordHasher:
    """
    Argon2id implementation of the password-hashing abstraction.
    """
    def __init__(self):
        self.ph = Argon2Hasher()

    def hash(self, password: str) -> str:
        return self.ph.hash(password)

    def verify(self, password: str, hashed: str) -> bool:
        try:
            return self.ph.verify(hashed, password)
        except VerifyMismatchError:
            return False

class AuthService:
    def __init__(self, db: Session):
        self.db = db
        self.hasher = PasswordHasher()

    def create_user(self, user_in: schemas.UserCreate) -> models.User:
        hashed_password = self.hasher.hash(user_in.password)
        db_user = models.User(
            email=user_in.email,
            password_hash=hashed_password
        )
        self.db.add(db_user)
        self.db.commit()
        self.db.refresh(db_user)
        return db_user

    def authenticate_user(self, email: str, password: str) -> models.User | None:
        user = self.db.query(models.User).filter(models.User.email == email).first()
        if not user:
            return None
        if not self.hasher.verify(password, user.password_hash):
            return None
        return user

    def create_session(self, user_id: int, expires_in_days: int = 7) -> models.Session:
        session_id = str(uuid.uuid4())
        expires_at = datetime.utcnow() + timedelta(days=expires_in_days)
        db_session = models.Session(
            id=session_id,
            user_id=user_id,
            expires_at=expires_at
        )
        self.db.add(db_session)
        self.db.commit()
        self.db.refresh(db_session)
        return db_session

    def get_session(self, session_id: str) -> models.Session | None:
        session = self.db.query(models.Session).filter(models.Session.id == session_id).first()
        if not session:
            return None
        if session.expires_at < datetime.utcnow():
            # Session expired, delete it
            self.db.delete(session)
            self.db.commit()
            return None
        return session

    def delete_session(self, session_id: str) -> None:
        session = self.db.query(models.Session).filter(models.Session.id == session_id).first()
        if session:
            self.db.delete(session)
            self.db.commit()

    def _sign_reset(self, message: str, password_hash: str) -> str:
        # Signing over the current password hash makes a token useless once the password changes.
        return hmac.new(RESET_SECRET, f"{message}:{password_hash}".encode(), hashlib.sha256).hexdigest()

    def generate_reset_token(self, user_id: int, expires_in_seconds: int = 3600) -> str:
        user = self.db.query(models.User).filter(models.User.id == user_id).one()
        message = f"{user_id}:{int(time.time()) + expires_in_seconds}"
        token_raw = f"{message}:{self._sign_reset(message, user.password_hash)}"
        return base64.urlsafe_b64encode(token_raw.encode()).decode()

    def validate_reset_token(self, token: str) -> int | None:
        try:
            token_raw = base64.urlsafe_b64decode(token.encode()).decode()
            user_id_str, expires_at_str, signature = token_raw.split(":")
            if int(time.time()) > int(expires_at_str):
                return None
            user = self.db.query(models.User).filter(models.User.id == int(user_id_str)).first()
            if not user:
                return None
            expected = self._sign_reset(f"{user_id_str}:{expires_at_str}", user.password_hash)
            return user.id if hmac.compare_digest(signature.encode(), expected.encode()) else None
        except (ValueError, OverflowError):
            return None

    def update_password(self, user_id: int, new_password: str) -> bool:
        user = self.db.query(models.User).filter(models.User.id == user_id).first()
        if not user:
            return False
        user.password_hash = self.hasher.hash(new_password)
        # Sign out every existing session for this account.
        self.db.query(models.Session).filter(models.Session.user_id == user_id).delete()
        self.db.commit()
        return True
