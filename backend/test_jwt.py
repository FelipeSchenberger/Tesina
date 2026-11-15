from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError

SECRET_KEY = "dev-secret-key-change-in-production"
ALGORITHM = "HS256"

def test_token():
    data = {"sub": "1"}
    expire = datetime.now(timezone.utc) + timedelta(minutes=60)
    to_encode = data.copy()
    to_encode.update({"exp": expire})
    
    print(f"To encode: {to_encode}")
    
    token = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    print(f"Token: {token}")
    
    try:
        decoded = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        print(f"Decoded: {decoded}")
    except JWTError as e:
        print(f"Decode failed: {e}")

if __name__ == "__main__":
    test_token()
