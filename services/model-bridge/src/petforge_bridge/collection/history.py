"""以时间倒序提供图鉴记录，读取不触发结算。"""


def history(profile):
    return tuple(reversed(profile.history))
