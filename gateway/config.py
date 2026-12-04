from arcade import setting

MIN_PASSWORD = 10
MAX_PASSWORD = 256
USERNAME_PATTERN = r"[A-Za-z0-9_]{3,20}"
RESERVED_NAMES = {"admin", "administrator", "root", "moderator", "mod", "system", "support", "staff",
                  "arcade", "gateway", "gamemaster", "official", "null", "undefined"}
OFFENSIVE_WORDS = {"idiot", "stupid", "loser", "nazi", "fuck", "shit", "bitch", "bastard"}
COMMON_PASSWORDS = {
    "password123", "password1234", "1234567890", "12345678910", "qwertyuiop", "qwerty12345",
    "iloveyou123", "abcdefghij", "abc1234567", "1q2w3e4r5t", "letmein123", "welcome123",
    "football123", "sunshine123", "princess123", "monkey12345", "dragon12345", "passw0rd123",
    "0987654321", "1111111111", "aaaaaaaaaa", "password!!", "administrator", "changeme123",
}
RESET_MINUTES = 30
SITE_URL = setting("SITE_URL", "http://localhost:3100")
GAME_ID_PREFIX = "AR-"
