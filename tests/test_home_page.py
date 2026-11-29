import re
from html import unescape

import pytest
from django.urls import reverse

from tests.branding import HOME_INTRO, without_approved_affiliation

pytestmark = pytest.mark.django_db


def visible_text(html: str) -> str:
    """Collapse markup to the whitespace-normalised text a reader would get."""
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split())


def hero_title(content: str) -> str:
    match = re.search(
        r'<h1[^>]*id="home-title"[^>]*>(?P<title>.*?)</h1>', content, re.S
    )
    assert match, "Home must render the Hero H1."
    return visible_text(match["title"])


def test_home_uses_approved_metadata_and_content(client):
    response = client.get(reverse("home"))

    assert response.status_code == 200
    content = response.content.decode()
    assert "<title>NULDL Armwrestling Club | Training and Community</title>" in content
    description = (
        "Learn armwrestling technique, practise under supervision and join a "
        "welcoming strength-sport community. Beginners are welcome."
    )
    assert f'<meta name="description" content="{description}">' in content
    assert f'<meta property="og:description" content="{description}">' in content
    assert "Studying chaotic upper-limb interactions since 2026." in content
    assert hero_title(content) == "Nonlinear Upper Limb Dynamics Laboratory"
    assert f'<p class="home-hero__intro">{HOME_INTRO}</p>' in content
    assert "New to Armwrestling?" in content
    assert "Join Us !" in content
    assert "Beginner Induction" in content
    assert "Supervised Practice" in content
    assert "Technique and Rules" in content
    assert "Community and Competition" in content
    assert "No previous experience is required" not in content
    assert "You will have time to ask questions" not in content
    assert "Open to New Participants" not in content


def test_home_displays_empty_upcoming_events(client):
    response = client.get(reverse("home"))

    content = response.content.decode()
    assert "Upcoming Events" in content
    assert "No upcoming events are currently available." in content
    assert f'href="{reverse("events:list")}"' in content
    assert "Register for this event" not in content
    assert "registration status" not in content.lower()


def test_anonymous_home_ctas_point_to_signup_usu_and_beginner_content(client):
    response = client.get(reverse("home"))

    content = response.content.decode()
    assert content.count(f'href="{reverse("account_signup")}"') >= 2
    signup = 'data-home-primary href="/accounts/signup/">Join the Club</a>'
    usu = 'href="https://usu.edu.au/clubs/armwrestling/">Join on USU</a>'
    beginners = 'href="#new-to-armwrestling">New to Armwrestling?</a>'
    assert content.index(signup) < content.index(usu) < content.index(beginners)


def test_member_home_hides_redundant_join_actions(client, verified_member):
    client.force_login(verified_member)

    response = client.get(reverse("home"))

    content = response.content.decode()
    assert "data-home-primary" not in content
    assert "data-session-join" not in content
    assert f'href="{reverse("account_signup")}"' not in content
    assert "Join the Club" not in content
    assert 'href="https://usu.edu.au/clubs/armwrestling/">Join on USU</a>' in content
    assert 'href="#new-to-armwrestling">New to Armwrestling?</a>' in content


def test_home_uses_responsive_logo_without_restricted_branding(client):
    response = client.get(reverse("home"))

    content = response.content.decode()
    for width in (480, 800, 1200):
        assert f"/static/images/brand/nuldl-club-logo-{width}.webp" in content
    assert 'width="800"' in content
    assert 'height="800"' in content
    assert 'alt="Nonlinear Upper Limb Dynamics Laboratory logo"' in content
    # Only the affiliation sentence submitted to USU may name the University.
    assert HOME_INTRO in content
    content = without_approved_affiliation(content)
    for restricted_term in (
        "USYD",
        "Sydney University",
        "University of Sydney",
    ):
        assert restricted_term not in content


def test_home_hero_uses_three_title_lines_tag_and_drawing_title_block(client):
    response = client.get(reverse("home"))

    content = response.content.decode()
    lines = re.findall(
        r'<span class="home-hero__title-line">(.*?)</span>\s*</span>', content, re.S
    )
    assert [visible_text(line) for line in lines] == [
        "Nonlinear",
        "Upper Limb Dynamics",
        "Laboratory",
    ]
    text = visible_text(content)
    assert "Research Field Studying chaotic upper-limb interactions since 2026." in text
    assert "Specimen 001" not in text
    assert "Dwg no. NULDL-001 Scale 1:1 Est. 2026" in text
    # The title block is decorative but stays readable by assistive technology.
    title_block = content[content.index('class="home-hero__titleblock"') :]
    assert 'aria-hidden="true"' not in title_block[: title_block.index("</section>")]


def test_home_specimen_layer_is_decorative_and_loaded_only_by_css(client):
    response = client.get(reverse("home"))

    content = response.content.decode()
    assert '<div class="hero-specimen" aria-hidden="true">' in content
    # The photo backs the whole Home page, not only the Hero.
    page_start = content.index('class="public-page home-page"')
    assert (
        page_start
        < content.index('class="hero-specimen"')
        < content.index('class="home-hero"')
    )
    # The light reveals only the photo: no force annotations or labels on it.
    for label in ("Fig. 01", "Contact point", "F = ?", "Direction: nonlinear"):
        assert label not in content
    assert "<svg" not in content[content.index('class="hero-specimen"') :][:2000]
    # The photo is a CSS background so narrow and touch screens never request it.
    assert "hero-specimen-1440.webp" not in content
