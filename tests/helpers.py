from voiceaudit.models import AGENT, USER, Call, Turn


def mk(*items, cid="T1"):
    """items: (speaker_letter, text[, start_ms, end_ms]); times auto-spaced 1s apart if omitted."""
    turns, t = [], 0
    for it in items:
        sp = AGENT if it[0] == "a" else USER
        if len(it) == 4:
            turns.append(Turn(sp, it[1], it[2], it[3]))
        else:
            turns.append(Turn(sp, it[1], t, t + 800))
            t += 1800
    return Call(cid, tuple(turns))
