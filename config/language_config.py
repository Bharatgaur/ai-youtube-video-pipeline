"""Single source of truth for language settings. One video per day, rotating through the levels."""

LANGUAGE_CONFIG = {
    "english": {
        "levels": ["beginner", "intermediate", "advance"],
        "level_labels": {"beginner": "Beginner", "intermediate": "Intermediate", "advance": "Advanced"},
        "host_names": {"beginner": "Emma", "intermediate": "Olivia", "advance": "Sophia"},
        "tts_voice": {
            "beginner": ("en-US-Wavenet-F", 0.75),
            "intermediate": ("en-US-Wavenet-C", 0.85),
            "advance": ("en-US-Wavenet-E", 0.95),
        },
        "words": {"long": "900-1200", "short": "90-110"},
        "youtube": {
            "category_id": "27",
            "default_language": "en",
            "channel_name": "English Learning Community",
            "tags": ["Learn English", "English Listening", "English Speaking", "English Story",
                     "Speaking Practice", "English Lesson"],
            "playlist_ids": {
                "beginner": "PLZeiPlKOLrj08uRWTQ77RjwsV9HhwM6bz",
                "intermediate": "PLZeiPlKOLrj3FccelUyZ5jVxl-YX-4aJ5",
                "advance": "PLZeiPlKOLrj0-O-XbaNtk0A7C5LwWgS2w",
                "short": "PLZeiPlKOLrj0NieRG0byglHtz1yXrdp5W",
            },
        },
    },
}
