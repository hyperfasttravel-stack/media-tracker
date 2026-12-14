import re


def parse_media_title(raw_title: str, duration_min: int = 24, hint_category: str | None = None) -> dict:
    text = (raw_title or "").strip()

    # Убираем хвосты сайтов и SEO-мусор
    text = re.split(r"\s+[—–|-]\s+(?:смотреть|онлайн|бесплатно|hd|1080|720|rutube|vk|youtube|lordfilm|jut\.su|anilibria|animego)", text, flags=re.I)[0]
    text = re.sub(r"(?:смотреть\s+онлайн.*|в\s+хорошем\s+качестве.*|\(\d{4}\).*)$", "", text, flags=re.I).strip()

    season = 1
    episode = 1
    has_episode = False

    # Формат S02E05 или s2e5
    m_se = re.search(r"\bS(\d{1,2})\s*E(\d{1,3})\b", text, flags=re.I)
    if m_se:
        season = int(m_se.group(1))
        episode = int(m_se.group(2))
        has_episode = True
        text = text[:m_se.start()].strip(" -—–:")
    else:
        # Формат "2 сезон 5 серия" или просто "5 серия"
        m_s = re.search(r"(\d{1,2})\s*сезон", text, flags=re.I)
        if m_s:
            season = int(m_s.group(1))
        m_e = re.search(r"(\d{1,4})\s*(?:серия|эпизод|выпуск)", text, flags=re.I)
        if m_e:
            episode = int(m_e.group(1))
            has_episode = True
        text = re.sub(r"(\d{1,2}\s*сезон|\d{1,4}\s*(?:серия|эпизод|выпуск)).*$", "", text, flags=re.I).strip(" -—–:")

    clean_title = re.sub(r"\s+", " ", text).strip() or "Неизвестный тайтл"

    # Определяем категорию: anime / series / movie
    if hint_category in ("anime", "series", "movie"):
        category = hint_category
    elif re.search(r"(аниме|anime|озвучка\s+(?:anilibria|студийная\s+банда|shiza|jam))", raw_title, flags=re.I):
        category = "anime"
    elif not has_episode and duration_min >= 65:
        category = "movie"
    elif has_episode:
        category = "anime" if duration_min <= 28 else "series"
    else:
        category = "anime" if duration_min <= 30 else "movie"

    slug = re.sub(r"[^a-zа-я0-9]+", "-", clean_title.lower()).strip("-") or "item"
    return {
        "title_ru": clean_title,
        "slug": f"{category}-{slug}",
        "category": category,
        "season": season,
        "episode": episode,
    }
