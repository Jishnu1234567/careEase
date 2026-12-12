from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token
)


def test_security():

    print("\n========== PASSWORD HASHING ==========")

    password = "CareEase@123"

    # Generate password hash
    hashed_password = hash_password(password)

    print("Original Password:", password)
    print("Generated Hash:", hashed_password)

    # Verify correct password
    is_valid = verify_password(password, hashed_password)

    print("Correct Password Verification:", is_valid)

    # Verify incorrect password
    is_invalid = verify_password("WrongPassword", hashed_password)

    print("Wrong Password Verification:", is_invalid)

    print("\n========== JWT TOKEN GENERATION ==========")

    # Generate access token
    token_data = {
        "sub": "1",
        "role": "patient"
    }

    token = create_access_token(token_data)

    print("JWT Token Generated Successfully!")
    print("Token:", token)

    print("\n========== JWT TOKEN VALIDATION ==========")

    decoded_token = decode_access_token(token)

    if decoded_token:
        print("Token Validation: Successful")
        print("User ID:", decoded_token.get("sub"))
        print("User Role:", decoded_token.get("role"))
    else:
        print("Token Validation: Failed")

    print("\n========== SECURITY TEST COMPLETED ==========")


if __name__ == "__main__":
    test_security()