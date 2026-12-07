"""Общие части страниц: первый визит, навигация и правовая информация."""

import json
import re
from html import escape, unescape
from pathlib import Path
from urllib.parse import urljoin

ROOT = Path(__file__).resolve().parent.parent
DIRECTIONS = {
    "therapy": "Лечение зубов", "children": "Детская стоматология",
    "hygiene": "Гигиена и профилактика", "ortho": "Исправление прикуса",
    "implantology": "Имплантация", "prosthetics": "Протезирование",
    "surgery": "Хирургия", "periodontics": "Лечение дёсен",
    "aesthetics": "Эстетика зубов", "diagnostics": "Приём и диагностика",
}


DIRECTION_PAGES = {
    "therapy": "restoration.html",
    "children": "children-dentistry.html",
    "hygiene": "dental-hygiene.html",
    "ortho": "orthodontics.html",
    "implantology": "implantation.html",
    "prosthetics": "prosthetics.html",
    "surgery": "oral-surgery.html",
    "periodontics": "gum-treatment.html",
    "aesthetics": "dental-aesthetics.html",
    "diagnostics": "dental-diagnostics.html",
}

NAV_DIRECTION_DESCRIPTIONS = {
    "therapy": "Кариес, восстановление, каналы",
    "children": "Приём и лечение молочных зубов",
    "hygiene": "Чистка, защита эмали",
    "ortho": "Брекеты и ортодонтический приём",
    "implantology": "Восстановление отсутствующих зубов",
    "prosthetics": "Коронки и съёмные конструкции",
    "surgery": "Удаление зубов и другие процедуры",
    "periodontics": "Пародонтологические процедуры",
    "aesthetics": "Виниры и отбеливание",
    "diagnostics": "Консультации и снимки",
}
FOOTER_DIRECTIONS = ("children", "therapy", "hygiene", "ortho", "implantology", "surgery")


def render_navigation(check):
    path = ROOT / "scripts/navigation.js"
    source = path.read_text()
    directions = [
        json.dumps([DIRECTIONS[key], description, DIRECTION_PAGES[key]], ensure_ascii=False)
        for key, description in NAV_DIRECTION_DESCRIPTIONS.items()
    ]
    markup = "    const directions = [\n" + ",\n".join("        " + row for row in directions) + "\n    ];"
    result = re.sub(r'^    const directions = \[.*?^    \];', lambda _: markup, source, flags=re.M | re.S)
    if source == result:
        return True
    if check:
        print(f"Нужно обновить {path.relative_to(ROOT)}")
        return False
    path.write_text(result)
    return True


def service_footer(source, prefix):
    def links(match):
        links_html = [
            f'            <a href="{prefix}{DIRECTION_PAGES[key]}">{DIRECTIONS[key]}</a>'
            for key in FOOTER_DIRECTIONS
        ]
        return match[1] + "\n".join(links_html) + "\n" + match[2]

    return re.sub(
        r'(<div class="micro">Услуги</div>\n).*?(          </div>)',
        links,
        source,
        count=1,
        flags=re.S,
    )


def breadcrumbs(title, direction=None):
    links = ['<li><a href="../index.html">Главная</a></li>']
    if direction:
        links.append('<li><a href="services.html">Услуги</a></li>')
        if title != DIRECTIONS[direction]:
            links.append(f'<li><a href="services.html#{direction}">{DIRECTIONS[direction]}</a></li>')
    links.append(f'<li><span aria-current="page" data-breadcrumb-current>{escape(title)}</span></li>')
    return '<nav class="breadcrumbs" aria-label="Вы здесь"><ol>\n' + "\n".join(links) + '\n</ol></nav>'


SITE_URL = "https://stomatologiya-apelsin.ru/"
SHARE_IMAGE = SITE_URL + "assets/clinic/share-preview.jpg"


def head_metadata(source):
    """Формирует превью и разметку из заголовка, канонического URL и видимых данных."""
    source = re.sub(r'    <!-- metadata:start -->.*?<!-- metadata:end -->\n', '', source, flags=re.S)
    title = " ".join(re.search(r'<title>(.*?)</title>', source, re.S)[1].split())
    description = re.search(r'<meta\s+name="description"\s+content="([^"]*)"\s*/>', source, re.S)
    canonical = re.search(r'<link rel="canonical" href="([^"]+)"', source)[1]
    prefix = "" if canonical == SITE_URL else "../"
    properties = {
        "og:type": "website",
        "og:locale": "ru_RU",
        "og:site_name": "Апельсин",
        "og:title": unescape(title),
        "og:description": unescape(description[1] if description else title),
        "og:url": canonical,
        "og:image": SHARE_IMAGE,
        "og:image:width": "1200",
        "og:image:height": "630",
        "og:image:alt": "Стоматологический кабинет клиники «Апельсин»",
    }
    markup = ['    <!-- metadata:start -->']
    markup.extend(f'    <meta property="{name}" content="{escape(value, quote=True)}" />' for name, value in properties.items())
    markup.extend([
        '    <meta name="twitter:card" content="summary_large_image" />',
        f'    <link rel="icon" href="{prefix}favicon.ico" sizes="any" />',
        f'    <link rel="icon" href="{prefix}favicon.svg" type="image/svg+xml" />',
        f'    <link rel="apple-touch-icon" href="{prefix}apple-touch-icon.png" />',
    ])
    if canonical == SITE_URL:
        markup.append('    <link rel="preload" href="assets/fonts/manrope-cyrillic-wght-normal.woff2" as="font" type="font/woff2" crossorigin />')
    if 'data-service-detail' in source:
        crumbs = re.search(r'<nav class="breadcrumbs".*?</nav>', source, re.S)[0]
        trail = re.findall(r'<li><a href="([^"]+)">(.*?)</a></li>', crumbs, re.S)
        current = re.search(r'<span aria-current="page" data-breadcrumb-current>(.*?)</span>', crumbs, re.S)[1]
        trail.append((canonical, current))
        items = []
        for position, (href, label) in enumerate(trail, 1):
            url = SITE_URL if href == "../index.html" else urljoin(canonical, href)
            items.append({"@type": "ListItem", "position": position, "name": unescape(label), "item": url})
        data = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": items}
        markup.append(schema_script(data))
    if canonical.endswith("/pages/doctors.html"):
        profiles = []
        for identifier, article in re.findall(r'<article class="profile-card" id="([^"]+)">(.*?)</article>', source, re.S):
            photo = re.search(r'<img src="([^"]+)"', article)[1]
            name = re.search(r'<h3>(.*?)</h3>', article, re.S)[1].strip()
            role = re.search(r'<p>(.*?)</p>', article, re.S)[1].strip()
            profiles.append({
                "@type": "Person",
                "name": unescape(name),
                "jobTitle": unescape(role),
                "url": canonical + "#" + identifier,
                "image": urljoin(canonical, photo),
                "worksFor": {"@id": SITE_URL + "#clinic", "@type": "Dentist", "name": "Апельсин"},
            })
        markup.append(schema_script({"@context": "https://schema.org", "@graph": profiles}))
    markup.append('    <!-- metadata:end -->')
    return source.replace('  </head>', "\n".join(markup) + "\n  </head>", 1)


def schema_script(data):
    payload = json.dumps(data, ensure_ascii=False, indent=2).replace("<", "\\u003c")
    return '    <script type="application/ld+json">\n' + "\n".join("      " + line for line in payload.splitlines()) + '\n    </script>'


def first_visit(identifier="first-visit"):
    return f'''<section class="first-visit-guide" id="{identifier}" aria-labelledby="{identifier}-title">
  <div class="visit-intro">
    <h2 id="{identifier}-title">Сначала — ваш вопрос.</h2>
    <p class="first-visit-lead">Не нужно разбираться в названиях процедур, чтобы обратиться в «Апельсин». Начните с того, что беспокоит именно вас.</p>
    <p>«Хочу проверить зубы», «Боюсь лечения», «Ищу врача для ребёнка» — с этого уже можно начать разговор с администратором.</p>
    <a class="content-link" href="tel:+74991853333">Обсудить первый визит</a>
  </div>
  <div class="visit-questions">
    <details open>
      <summary>Что сказать при записи?</summary>
      <p>Расскажите, что беспокоит и к какому времени вам удобно прийти. Для ребёнка назовите возраст. Уточните, кто принимает с таким вопросом, сколько стоит консультация и что в неё входит.</p>
      <p>Если тревожитесь, скажите об этом заранее. Обсудите с врачом свои опасения и возможность перерывов.</p>
    </details>
    <details>
      <summary>Что взять с собой?</summary>
      <p>Документ, удостоверяющий личность; имеющиеся снимки и заключения; список лекарств и сведения об аллергиях. Для ребёнка уточните документы ребёнка и законного представителя при записи.</p>
      <p>Дополнительные снимки заранее без назначения делать не нужно: необходимое обследование определяет врач.</p>
    </details>
    <details>
      <summary>О чём спросить перед лечением?</summary>
      <p>Какие есть варианты? Зачем нужна диагностика? Что входит в расчёт, а что оплачивается отдельно? Сколько этапов предстоит?</p>
      <p>Сохраните эти вопросы или задайте свои. Состав приёма и решение о процедурах обсудите с врачом.</p>
    </details>
  </div>
</section>'''


def contact_callout(prefix="", home=False):
    heading = "Запишитесь на консультацию" if home else "Давайте обсудим ваш вопрос"
    modifier = " contact-callout--booking" if home else ""
    return f'''<section class="panel contact-callout{modifier}" id="booking" aria-labelledby="booking-title">
  <div>
    <h2 id="booking-title">{heading}</h2>
    <p data-booking-description>Позвоните администратору: уточните специалиста, стоимость консультации и удобное время. Не обязательно заранее выбирать процедуру.</p>
    <p class="selected-doctor" id="selected-doctor" hidden></p>
  </div>
  <div class="contact-callout__actions">
    <a class="locbutton" href="tel:+74991853333">Позвонить для консультации</a>
    <a class="content-link" id="booking-email" href="mailto:info@stomatologiya-apelsin.ru?subject=Запись%20на%20приём">Написать на электронную почту</a>
    <a class="content-link" href="{prefix}first-visit.html">Что уточнить перед визитом</a>
  </div>
</section>'''


def callback_form(prefix="", show_phone=True):
    fallback = '''  <div data-callback-phone>
    <h2 id="request-title">Запишитесь на консультацию</h2>
    <p>Администратор поможет выбрать специалиста и время приёма.</p>
    <a class="locbutton" href="tel:+74991853333">Позвонить в клинику</a>
  </div>
'''
    hidden = "" if show_phone else " hidden"
    return f'''<section class="panel callback-section" id="request" aria-labelledby="request-title"{hidden}>
{fallback if show_phone else ""}  <div data-callback-intro hidden>
    <h2>Оставьте номер для обратного звонка</h2>
    <p>Администратор свяжется с вами, чтобы уточнить специалиста и время консультации.</p>
    <a class="content-link" href="tel:+74991853333">Позвонить: +7 (499) 185-33-33</a>
  </div>
  <form class="callback-form" data-callback-form action="/api/callback" method="post" novalidate hidden>
    <div class="callback-field">
      <label for="callback-name">ФИО</label>
      <input id="callback-name" name="name" autocomplete="name" maxlength="80" minlength="2" required aria-describedby="callback-name-error" />
      <p class="field-error" id="callback-name-error" hidden></p>
    </div>
    <div class="callback-field">
      <label for="callback-phone">Номер телефона</label>
      <input id="callback-phone" name="phone" type="tel" inputmode="tel" autocomplete="tel" maxlength="40" placeholder="Например, +7 999 123-45-67" required aria-describedby="callback-phone-error" />
      <p class="field-error" id="callback-phone-error" hidden></p>
    </div>
    <div class="callback-consent">
      <label><input type="checkbox" name="consent" required aria-describedby="callback-consent-error" /><span>Даю <a href="{prefix}personal-data-consent.html" target="_blank" rel="noopener">согласие на обработку персональных данных</a> для обратного звонка.</span></label>
      <p class="field-error" id="callback-consent-error" hidden></p>
    </div>
    <p class="callback-policy"><a href="{prefix}privacy-policy.html" target="_blank" rel="noopener">Политика конфиденциальности</a></p>
    <button class="locbutton" type="submit">Оставить заявку</button>
    <p class="callback-status" role="status" aria-live="polite" tabindex="-1" hidden></p>
  </form>
</section>'''


def legal_footer(prefix):
    return f'''<div class="footer-legal">
  <p class="footer-medical">Имеются противопоказания. Необходима консультация специалиста.</p>
  <div class="footer-company">
    <p>© 2026 «Апельсин» · ООО «Медицинские системы»</p>
    <a href="{prefix}clinic.html#licenses">Лицензия № ЛО-77-01-014479</a>
    <p>ИНН 7722351610 · ОГРН 5157746275902</p>
    <a href="{prefix}privacy-policy.html">Политика конфиденциальности</a>
  </div>
  <p>Сайт носит информационный характер и не является публичной офертой. Стоимость лечения уточняется после диагностики.</p>
</div>'''


def render(check=False):
    valid = render_navigation(check)
    for path in [ROOT / "index.html", *sorted((ROOT / "pages").glob("*.html"))]:
        if path.name.startswith("price-"):
            continue
        source = path.read_text()
        result = source
        prefix = "pages/" if path.name == "index.html" else ""
        if '<div class="footer-legal">' in result:
            result = re.sub(r'<div class="footer-legal">.*?(?=\s*</footer>)', legal_footer(prefix), result, count=1, flags=re.S)
        else:
            result = re.sub(r'<div class="foot-end">.*?</div>', legal_footer(prefix), result, count=1, flags=re.S)
        if 'styles/patient-experience.css' not in result:
            css_prefix = "" if path.name == "index.html" else "../"
            result = result.replace('  </head>', f'    <link rel="stylesheet" href="{css_prefix}styles/patient-experience.css" />\n  </head>')
        css_prefix = "" if path.name == "index.html" else "../"
        if 'styles/experience-polish.css' not in result:
            result = result.replace('  </head>', f'    <link rel="stylesheet" href="{css_prefix}styles/experience-polish.css" />\n  </head>')
        if 'scripts/interactions.js' not in result:
            result = result.replace('  </body>', f'    <script src="{css_prefix}scripts/interactions.js" defer></script>\n  </body>')
        if path.name != "index.html" and 'class="breadcrumbs"' not in result:
            title = re.search(r'<h1\b[^>]*>(.*?)</h1>', result, re.S)
            if title:
                label = ' '.join(re.sub(r'<[^>]*>', '', title[1]).split())
                result = re.sub(r'(<main\b[^>]*>)', lambda m: m[0] + '\n' + breadcrumbs(label), result, count=1)
        result = re.sub(
            r'<span class="nav-hours">\s*Пн–Пт <span class="nav-time-range">9–21</span> · Сб–Вс <span class="nav-time-range">10–19</span>\s*</span>',
            '<span class="nav-hours"><span class="nav-time-range">Пн–Пт 9–21</span> <span class="nav-time-range">Сб–Вс 10–19</span></span>',
            result,
        )
        if '<!-- contact-request:start -->' in result:
            request = "<!-- contact-request:start -->\n" + callback_form(prefix, show_phone=False) + "\n<!-- contact-request:end -->"
            result = re.sub(r'<!-- contact-request:start -->.*?<!-- contact-request:end -->', lambda _: request, result, flags=re.S)
        result = head_metadata(service_footer(result, prefix))
        if result != source:
            if check:
                print(f"Нужно обновить {path.relative_to(ROOT)}")
                valid = False
            else:
                path.write_text(result)
    return valid


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    raise SystemExit(0 if render(parser.parse_args().check) else 1)
