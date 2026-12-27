"""A line is (speaker, text, pause before it in seconds[, acting])."""
VOICE = {'jake': ('bm_george', 0.92), 'david': ('bm_lewis', 0.98)}
SCENES = {
    's01': [
        ('david', "You've been staring at that wall for an hour.", 0.8, dict(emo='amused', arm='offer')),
        ('jake', "The wall is fine. It's the clock that bothers me.", 0.5, dict(emo='focused', react={'david': 'curious'})),
        ('david', "What's wrong with the clock?", 0.4, dict(emo='curious')),
        ('jake', "Nothing. That's the problem. Someone has fixed it.", 0.6, dict(emo='suspicious', push=True, react={'david': 'surprised'})),
    ],
}
TAIL = {'s01': 1.2}      # seconds kept after the last line
