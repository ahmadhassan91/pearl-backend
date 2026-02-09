import sys
import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from passlib.context import CryptContext

# Setup path
# On Heroku, /app is root, so 'app' module is directly importable
sys.path.append(os.getcwd())

from app.core.config import settings
from app.models.database import User

# Setup DB
db_url = str(settings.DATABASE_URL).replace("postgres://", "postgresql://")
print(f"Connecting to: {db_url}")
engine = create_engine(db_url)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
db = SessionLocal()

# Setup Auth
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def reset_admin():
    email = "admin@cite.io"
    password = "admin123"
    
    print(f"Resetting user {email}...")
    
    # Check existing
    user = db.query(User).filter(User.email == email).first()
    if user:
        print(f"Found existing user. ID: {user.id}")
        print(f"Current Hash: {user.hashed_password}")
        db.delete(user)
        db.commit()
        print("Deleted user.")
        
    # Create new
    print(f"Hashing password '{password}'...")
    hashed = pwd_context.hash(password)
    print(f"New Hash: {hashed}")
    
    new_user = User(
        email=email,
        hashed_password=hashed,
        full_name="Admin User",
        role="admin"
    )
    db.add(new_user)
    db.commit()
    print("Created new user.")
    
    # Verify
    saved = db.query(User).filter(User.email == email).first()
    print(f"Saved Hash: {saved.hashed_password}")
    
    if pwd_context.verify(password, saved.hashed_password):
        print("VERIFICATION SUCCESSFUL: Password matches.")
    else:
        print("VERIFICATION FAILED: Password does not match.")

if __name__ == "__main__":
    try:
        reset_admin()
    except Exception as e:
        print(f"Error: {e}")
    finally:
        db.close()
