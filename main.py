import flet as ft
import math
from datetime import datetime, timedelta

# --- 1. HIGH-PRECISION PURE PYTHON ENGINE (APK SAFE - ZERO C DEPENDENCIES) ---

SIGNS = ["Ari", "Tau", "Gem", "Can", "Leo", "Vir", "Lib", "Sco", "Sag", "Cap", "Aqu", "Pis"]
SIGN_LORDS = ["Ma", "Ve", "Me", "Mo", "Su", "Me", "Ve", "Ma", "Ju", "Sa", "Sa", "Ju"]
DASHA_LORDS = ["Ke", "Ve", "Su", "Mo", "Ma", "Ra", "Ju", "Sa", "Me"]
DASHA_YEARS = [7, 20, 6, 10, 7, 18, 16, 19, 17]
WEEKDAY_LORDS = ["Mo", "Ma", "Me", "Ju", "Ve", "Sa", "Su"]

CITIES = {
    "Mumbai (NSE)": ("19.0549", "72.8692"),
    "Hyderabad": ("17.3850", "78.4867"),
    "Vijayawada": ("16.5062", "80.6480"),
    "New Delhi": ("28.6139", "77.2090"),
    "Custom": ("", ""),
}

def norm360(d):
    return d % 360.0

def format_dms_only(deg):
    deg = norm360(deg)
    rem = deg % 30
    d = int(rem)
    m_f = (rem - d) * 60.0
    m = int(m_f)
    s = int(round((m_f - m) * 60.0))
    if s == 60:
        s = 0
        m += 1
    if m == 60:
        m = 0
        d += 1
    return f"{d:02d}°{m:02d}'{s:02d}\""

def format_sign_dms(deg):
    deg = norm360(deg)
    sign_idx = int(deg // 30)
    return f"{SIGNS[sign_idx]} {format_dms_only(deg)}"

def get_kp_lords_5(deg):
    deg = norm360(deg)
    sign_idx = int(deg // 30)
    sign_name = SIGNS[sign_idx]
    sign_lord = SIGN_LORDS[sign_idx]

    total_mins = deg * 60.0
    nak_idx = int(total_mins // 800.0)
    star_lord_idx = nak_idx % 9
    star_lord = DASHA_LORDS[star_lord_idx]
    rem_nak = total_mins % 800.0

    # Level 3: Sub Lord
    sub_lord, sub_start, sub_span, sub_lord_idx = "", 0.0, 0.0, 0
    for i in range(9):
        idx = (star_lord_idx + i) % 9
        span = (DASHA_YEARS[idx] / 120.0) * 800.0
        if rem_nak < sub_start + span or i == 8:
            sub_lord, sub_span, sub_lord_idx = DASHA_LORDS[idx], span, idx
            break
        sub_start += span

    # Level 4: Sub-Sub Lord (SSL)
    rem_sub = rem_nak - sub_start
    ss_lord, ss_start, ss_span, ss_lord_idx = "", 0.0, 0.0, 0
    for i in range(9):
        idx = (sub_lord_idx + i) % 9
        span = (DASHA_YEARS[idx] / 120.0) * sub_span
        if rem_sub < ss_start + span or i == 8:
            ss_lord, ss_span, ss_lord_idx = DASHA_LORDS[idx], span, idx
            break
        ss_start += span

    # Level 5: Sub-Sub-Sub Lord (SSSL)
    rem_ss = rem_sub - ss_start
    sss_lord, sss_start = "", 0.0
    for i in range(9):
        idx = (ss_lord_idx + i) % 9
        span = (DASHA_YEARS[idx] / 120.0) * ss_span
        if rem_ss < sss_start + span or i == 8:
            sss_lord = DASHA_LORDS[idx]
            break
        sss_start += span

    return sign_name, sign_lord, star_lord, sub_lord, ss_lord, sss_lord

def get_day_lord(dt_ist):
    effective_dt = dt_ist - timedelta(hours=6)
    return WEEKDAY_LORDS[effective_dt.weekday()]

def get_julian_day(dt_utc):
    y, m = dt_utc.year, dt_utc.month
    d = dt_utc.day + (dt_utc.hour + dt_utc.minute / 60.0 + dt_utc.second / 3600.0) / 24.0
    if m <= 2:
        y -= 1
        m += 12
    A = y // 100
    B = 2 - A + (A // 4)
    return int(365.25 * (y + 4716)) + int(30.6001 * (m + 1)) + d + B - 1524.5

def get_delta_t(year):
    t = year - 2000.0
    if 2005 <= year <= 2050:
        return 62.92 + 0.32217 * t + 0.005589 * (t ** 2)
    return 63.86 + 0.3345 * t - 0.060374 * (t ** 2) + 0.0017275 * (t ** 3)

def get_new_kp_ayanamsa(jd_tt):
    T = (jd_tt - 2451545.0) / 36525.0
    ayan = 23.85485 + (5028.796195 * T + 1.1054348 * T * T) / 3600.0
    omega = math.radians(norm360(125.04452 - 1934.136261 * T))
    L_sun = math.radians(norm360(280.4665 + 36000.7698 * T))
    L_moon = math.radians(norm360(218.3165 + 481267.8813 * T))
    d_psi = (-17.20 * math.sin(omega) - 1.32 * math.sin(2 * L_sun) - 0.23 * math.sin(2 * L_moon) + 0.21 * math.sin(2 * omega)) / 3600.0
    return ayan + d_psi, d_psi

def calc_placidus_cusps(jd_ut, jd_tt, lat, lon, ayanamsa, d_psi):
    T = (jd_tt - 2451545.0) / 36525.0
    omega = math.radians(norm360(125.04452 - 1934.136261 * T))
    d_eps = (9.20 * math.cos(omega)) / 3600.0
    eps = math.radians(23.4392911 - (46.8150 * T) / 3600.0 + d_eps)

    gmst = norm360(280.46061837 + 360.98564736629 * (jd_ut - 2451545.0) + 0.000387933 * T * T)
    gast = norm360(gmst + d_psi * math.cos(eps))
    ramc = math.radians(norm360(gast + lon))
    phi = math.radians(lat)

    mc = norm360(math.degrees(math.atan2(math.sin(ramc), math.cos(ramc) * math.cos(eps))))
    if abs(((mc - math.degrees(ramc) + 180) % 360) - 180) > 90:
        mc = norm360(mc + 180)

    asc = norm360(math.degrees(math.atan2(math.cos(ramc), -(math.sin(ramc) * math.cos(eps) + math.tan(phi) * math.sin(eps)))))

    def find_cusp(ramc_offset_deg, factor, is_nocturnal=False):
        ra = ramc + math.radians(ramc_offset_deg)
        for _ in range(30):
            lam = math.atan2(math.sin(ra), math.cos(ra) * math.cos(eps))
            decl = math.asin(math.sin(eps) * math.sin(lam))
            ad = math.asin(max(-1.0, min(1.0, math.tan(phi) * math.tan(decl))))
            if not is_nocturnal:
                ra = ramc + factor * (math.pi / 2.0 + ad)
            else:
                ra = ramc + math.pi - factor * (math.pi / 2.0 - ad)
        cusp = norm360(math.degrees(math.atan2(math.sin(ra), math.cos(ra) * math.cos(eps))))
        ra_deg = norm360(math.degrees(ra))
        if abs(((cusp - ra_deg + 180) % 360) - 180) > 90:
            cusp = norm360(cusp + 180)
        return cusp

    c11 = find_cusp(30, 1.0 / 3.0, False)
    c12 = find_cusp(60, 2.0 / 3.0, False)
    c2 = find_cusp(120, 2.0 / 3.0, True)
    c3 = find_cusp(150, 1.0 / 3.0, True)

    trop_cusps = [
        asc, c2, c3, norm360(mc + 180), norm360(c11 + 180), norm360(c12 + 180),
        norm360(asc + 180), norm360(c2 + 180), norm360(c3 + 180), mc, c11, c12
    ]
    return [norm360(c - ayanamsa) for c in trop_cusps]

def calc_moon_elp2000(T):
    Lp = norm360(218.3164477 + 481267.88123421 * T - 0.0015786 * T**2 + T**3 / 538841.0)
    D = math.radians(norm360(297.8501921 + 445267.1114034 * T - 0.0018819 * T**2 + T**3 / 545868.0))
    M = math.radians(norm360(357.5291092 + 35999.0502909 * T - 0.0001536 * T**2))
    Mp = math.radians(norm360(134.9633964 + 477198.8675055 * T + 0.0087414 * T**2 + T**3 / 69699.0))
    F = math.radians(norm360(93.2720950 + 483202.0175233 * T - 0.0036539 * T**2))

    A1 = math.radians(norm360(119.75 + 131.849 * T))
    A2 = math.radians(norm360(53.09 + 479264.290 * T))
    E = 1.0 - 0.002516 * T - 0.0000074 * T**2

    terms = [
        (0,0,1,0,6288774), (2,0,-1,0,1274027), (2,0,0,0,658314), (0,0,2,0,213618),
        (0,1,0,0,-185116), (0,0,0,2,-114332), (2,0,-2,0,58793), (2,-1,-1,0,57066),
        (2,0,1,0,53322), (2,-1,0,0,45758), (0,1,-1,0,-40923), (1,0,0,0,-34720),
        (0,1,1,0,-30383), (2,0,0,-2,15327), (0,0,1,2,-12528), (0,0,1,-2,10980),
        (4,0,-1,0,10675), (0,0,3,0,10034), (4,0,-2,0,8548), (2,1,-1,0,-7888),
        (2,1,0,0,-6766), (1,0,-1,0,-5163), (1,1,0,0,4987), (2,-1,1,0,4036),
        (2,0,2,0,3994), (4,0,0,0,3861), (2,0,-3,0,3665), (0,1,-2,0,-2689),
        (2,0,-1,2,-2602), (2,-1,-2,0,2390), (1,0,1,0,-2348), (2,-2,0,0,2236),
        (0,1,2,0,-2120), (0,2,0,0,-2069), (2,-2,-1,0,2048), (2,0,1,-2,-1773),
        (2,0,0,2,-1595), (4,-1,-1,0,1215), (0,0,2,2,-1110), (3,0,-1,0,-892),
        (2,1,1,0,-810), (4,-1,-2,0,759), (0,2,-1,0,-713), (2,2,-1,0,-700),
        (2,1,-2,0,691), (2,-1,0,-2,596), (4,0,1,0,549), (0,0,4,0,537),
        (4,-1,0,0,520), (1,0,-2,0,-487), (2,1,0,-2,-399), (0,0,2,-2,-381),
        (1,1,1,0,351), (3,0,-2,0,-340), (4,0,-3,0,330), (2,-1,2,0,327),
        (0,2,1,0,-323), (1,1,-1,0,299), (2,0,3,0,294)
    ]

    sum_l = 0.0
    for d_c, m_c, mp_c, f_c, coeff in terms:
        val = coeff * math.sin(d_c * D + m_c * M + mp_c * Mp + f_c * F)
        if abs(m_c) == 1:
            val *= E
        elif abs(m_c) == 2:
            val *= E * E
        sum_l += val

    sum_l += 3958 * math.sin(A1) + 1962 * math.sin(math.radians(Lp) - F) + 318 * math.sin(A2)
    return norm360(Lp + sum_l / 1000000.0)

def calc_planets_raw(jd_tt, ayanamsa, d_psi):
    d = jd_tt - 2451545.0
    T = d / 36525.0

    def solve_kepler(M_deg, e):
        M = math.radians(norm360(M_deg))
        E = M + e * math.sin(M) * (1.0 + e * math.cos(M))
        for _ in range(12):
            E = E - (E - e * math.sin(E) - M) / (1.0 - e * math.cos(E))
        return E

    L0 = norm360(280.4664567 + 360007.6982779 * (T / 10.0) + 0.03032028 * (T / 10.0)**2)
    M_s = math.radians(norm360(357.5291092 + 35999.0502909 * T - 0.0001536 * T**2))
    C_s = ((1.914602 - 0.004817 * T - 0.000014 * T**2) * math.sin(M_s)
           + (0.019993 - 0.000101 * T) * math.sin(2 * M_s)
           + 0.000289 * math.sin(3 * M_s))
    sun_true = norm360(L0 + C_s)
    omega = math.radians(norm360(125.04 - 1934.136 * T))
    sun_app = norm360(sun_true - 0.00569 - 0.00478 * math.sin(omega))

    moon_app = norm360(calc_moon_elp2000(T) + d_psi)

    R_e = 1.00014 - 0.01671 * math.cos(M_s) - 0.00014 * math.cos(2 * M_s)
    lon_e = math.radians(norm360(sun_true + 180.0))
    xe, ye = R_e * math.cos(lon_e), R_e * math.sin(lon_e)

    M_ve = math.radians(norm360(181.9798 + 58517.815676 * T))
    M_ma = math.radians(norm360(355.4330 + 19140.299303 * T))
    M_ju = math.radians(norm360(19.8950 + 0.0830853001 * d))
    M_sa = math.radians(norm360(316.9670 + 0.0334442282 * d))

    pert_ve = 0.00313 * math.cos(2 * M_s - 2 * M_ve - math.radians(148.2)) + 0.00198 * math.cos(3 * M_s - 3 * M_ve + math.radians(2.5))
    pert_ma = -0.01133 * math.sin(3 * M_ju - 8 * M_ma + 4 * M_s) - 0.00933 * math.cos(3 * M_ju - 8 * M_ma + 4 * M_s)
    pert_ju = (-0.332 * math.sin(2 * M_ju - 5 * M_sa - math.radians(67.6))
               - 0.056 * math.sin(2 * M_ju - 2 * M_sa + math.radians(21))
               + 0.042 * math.sin(3 * M_ju - 5 * M_sa + math.radians(21))
               - 0.036 * math.sin(M_ju - 2 * M_sa))
    pert_sa = (0.812 * math.sin(2 * M_ju - 5 * M_sa - math.radians(67.6))
               - 0.229 * math.cos(2 * M_ju - 4 * M_sa - math.radians(2))
               + 0.119 * math.sin(M_ju - 2 * M_sa - math.radians(3))
               + 0.046 * math.sin(2 * M_ju - 6 * M_sa - math.radians(69)))

    elements = {
        "Me": (48.3313 + 3.24587e-5 * d, 7.0047 + 5.00e-8 * d, 29.1241 + 1.01444e-5 * d, 0.38709893, 0.20563069 + 5.59e-10 * d, 168.6562, 4.0923344368, 0.0),
        "Ve": (76.6799 + 2.46590e-5 * d, 3.3946 + 2.75e-8 * d, 54.8910 + 1.38374e-5 * d, 0.72333199, 0.00677323 - 1.302e-9 * d, 48.0052, 1.6021302244, pert_ve),
        "Ma": (49.5574 + 2.11081e-5 * d, 1.8497 - 1.78e-8 * d, 286.5016 + 2.92961e-5 * d, 1.52366231, 0.09341233 + 2.516e-9 * d, 18.6021, 0.5240207766, pert_ma),
        "Ju": (100.4542 + 2.76854e-5 * d, 1.3030 - 1.557e-7 * d, 273.8777 + 1.64505e-5 * d, 5.20336301, 0.04839266 + 4.469e-9 * d, 19.8950, 0.0830853001, pert_ju),
        "Sa": (113.6634 + 2.38980e-5 * d, 2.4886 - 1.081e-7 * d, 339.3939 + 2.97661e-5 * d, 9.53707032, 0.05415060 - 9.499e-9 * d, 316.9670, 0.0334442282, pert_sa),
    }

    trop = {"Su": sun_app, "Mo": moon_app}
    for p, (N_d, i_d, w_d, a, e, M0, n, pert) in elements.items():
        N, i, w = math.radians(norm360(N_d)), math.radians(i_d), math.radians(norm360(w_d))
        M = norm360(M0 + n * d)
        E = solve_kepler(M, e)
        xv = a * (math.cos(E) - e)
        yv = a * (math.sqrt(1.0 - e * e) * math.sin(E))
        v = math.atan2(yv, xv)
        r = math.sqrt(xv * xv + yv * yv)
        xh = r * (math.cos(N) * math.cos(v + w) - math.sin(N) * math.sin(v + w) * math.cos(i))
        yh = r * (math.sin(N) * math.cos(v + w) + math.cos(N) * math.sin(v + w) * math.cos(i))
        xg, yg = xh - xe, yh - ye
        lon_geo = norm360(math.degrees(math.atan2(yg, xg)) + pert + d_psi - 0.00569)
        trop[p] = lon_geo

    rahu_trop = norm360(125.0445550 - 1934.1361849 * T + 0.0020762 * T**2 + d_psi)
    trop["Ra"] = rahu_trop
    trop["Ke"] = norm360(rahu_trop + 180.0)

    order = ["Su", "Mo", "Ma", "Me", "Ju", "Ve", "Sa", "Ra", "Ke"]
    return {p: norm360(trop[p] - ayanamsa) for p in order}

def get_planets_with_retrograde(jd_tt, ayanamsa, d_psi):
    p_now = calc_planets_raw(jd_tt, ayanamsa, d_psi)
    p_prev = calc_planets_raw(jd_tt - 0.05, ayanamsa, d_psi)
    result = {}
    for p in p_now:
        diff = (p_now[p] - p_prev[p] + 180) % 360 - 180
        is_retro = diff < 0
        result[p] = (p_now[p], is_retro)
    return result

def get_house_for_planet(p_deg, cusps):
    for i in range(12):
        c_start = cusps[i]
        c_end = cusps[(i + 1) % 12]
        if c_start < c_end:
            if c_start <= p_deg < c_end:
                return f"H{i+1}"
        else:
            if p_deg >= c_start or p_deg < c_end:
                return f"H{i+1}"
    return "H1"

# --- VIMSHOTTARI DASHA GENERATOR (DBASP - 5 LEVELS) ---

def generate_sub_periods(start_dt, duration_days, start_lord_idx):
    periods = []
    curr_dt = start_dt
    for i in range(9):
        idx = (start_lord_idx + i) % 9
        lord = DASHA_LORDS[idx]
        sub_days = duration_days * (DASHA_YEARS[idx] / 120.0)
        end_dt = curr_dt + timedelta(days=sub_days)
        periods.append({
            "lord": lord,
            "lord_idx": idx,
            "start": curr_dt,
            "end": end_dt,
            "days": sub_days
        })
        curr_dt = end_dt
    return periods

def get_mahadashas(moon_deg, birth_dt):
    total_mins = norm360(moon_deg) * 60.0
    nak_idx = int(total_mins // 800.0)
    start_lord_idx = nak_idx % 9
    rem_nak = total_mins % 800.0
    passed_fraction = rem_nak / 800.0

    first_dasha_years = DASHA_YEARS[start_lord_idx]
    days_per_year = 365.2425
    elapsed_days = passed_fraction * first_dasha_years * days_per_year
    curr_start = birth_dt - timedelta(days=elapsed_days)

    mahadashas = []
    for i in range(9):
        idx = (start_lord_idx + i) % 9
        lord = DASHA_LORDS[idx]
        dur_days = DASHA_YEARS[idx] * days_per_year
        end_dt = curr_start + timedelta(days=dur_days)
        mahadashas.append({
            "lord": lord,
            "lord_idx": idx,
            "start": curr_start,
            "end": end_dt,
            "days": dur_days
        })
        curr_start = end_dt
    return mahadashas

# --- SUNIL GONDHALEKAR 4-STEP & WESTERN ASPECTS ---

def get_western_aspects(target_planet, planets_deg_dict, orb=3.5):
    if target_planet not in planets_deg_dict:
        return {}
    t_deg = planets_deg_dict[target_planet]
    aspect_angles = {0: "Conj", 60: "Sext", 90: "Squ", 120: "Trin", 180: "Opp"}
    matched = {}
    for p, deg in planets_deg_dict.items():
        if p == target_planet:
            continue
        diff = abs((deg - t_deg + 180) % 360 - 180)
        for ang, name in aspect_angles.items():
            if abs(diff - ang) <= orb:
                matched[p] = name
                break
    return matched


# --- 2. FLET MOBILE UI APPLICATION (WITH SYSTEM / WHITE / BLACK THEMES) ---

def main(page: ft.Page):
    page.title = "KP Astrology Pro - 4-Step & DBASP"
    page.theme_mode = ft.ThemeMode.SYSTEM
    page.padding = 10
    page.scroll = ft.ScrollMode.AUTO

    def is_dark_active():
        if page.theme_mode == ft.ThemeMode.DARK:
            return True
        if page.theme_mode == ft.ThemeMode.LIGHT:
            return False
        return page.platform_brightness == ft.Brightness.DARK

    # Dynamic Title & Info Text References
    app_title = ft.Text("KP Astrology Pro (4-Step & DBASP)", size=17, weight=ft.FontWeight.BOLD)
    status_text = ft.Text("100% Offline Engine (VSOP87 + ELP2000 + Placidus)", size=12, weight=ft.FontWeight.W_500)
    selected_info = ft.Text("Tap any Planet/House to highlight, or use Sunil Gondhalekar 4-Step Theory below.", size=12, italic=True)

    def apply_theme_colors():
        dark = is_dark_active()
        page.bgcolor = "#000000" if dark else "#FFFFFF"
        app_title.color = ft.Colors.INDIGO_200 if dark else ft.Colors.INDIGO_900
        status_text.color = ft.Colors.BLUE_GREY_200 if dark else ft.Colors.BLUE_GREY_700
        selected_info.color = ft.Colors.CYAN_200 if dark else ft.Colors.INDIGO

    def on_theme_change(e):
        val = list(e.control.selected)[0]
        if val == "system":
            page.theme_mode = ft.ThemeMode.SYSTEM
        elif val == "light":
            page.theme_mode = ft.ThemeMode.LIGHT
        elif val == "dark":
            page.theme_mode = ft.ThemeMode.DARK
        apply_theme_colors()
        render_all()
        page.update()

    def on_brightness_change(e):
        if page.theme_mode == ft.ThemeMode.SYSTEM:
            apply_theme_colors()
            render_all()
            page.update()

    page.on_platform_brightness_change = on_brightness_change

    theme_selector = ft.SegmentedButton(
        selected={"system"},
        allow_multiple_selection=False,
        on_change=on_theme_change,
        segments=[
            ft.Segment(value="system", label=ft.Text("System", size=11), icon=ft.Icon(ft.Icons.BRIGHTNESS_AUTO, size=14)),
            ft.Segment(value="light", label=ft.Text("White", size=11), icon=ft.Icon(ft.Icons.LIGHT_MODE, size=14)),
            ft.Segment(value="dark", label=ft.Text("Black", size=11), icon=ft.Icon(ft.Icons.DARK_MODE, size=14)),
        ],
    )

    today_str = datetime.now().strftime("%Y-%m-%d")
    lat_input = ft.TextField(label="Latitude", value="19.0549", expand=True, dense=True)
    lon_input = ft.TextField(label="Longitude", value="72.8692", expand=True, dense=True)

    def on_city_change(e):
        selected = city_dropdown.value
        if selected in CITIES and selected != "Custom":
            lat_val, lon_val = CITIES[selected]
            lat_input.value = lat_val
            lon_input.value = lon_val
            page.update()

    def on_manual_coord_change(e):
        city_dropdown.value = "Custom"
        page.update()

    lat_input.on_change = on_manual_coord_change
    lon_input.on_change = on_manual_coord_change

    city_dropdown = ft.Dropdown(
        label="Select City (Default: Mumbai NSE)",
        value="Mumbai (NSE)",
        options=[ft.dropdown.Option(city) for city in CITIES.keys()],
        on_change=on_city_change,
        dense=True,
    )

    date_input = ft.TextField(label="Date (YYYY-MM-DD)", value=today_str, expand=True, dense=True)
    time_input = ft.TextField(label="Time (HH:MM:SS IST)", value="09:15:00", expand=True, dense=True)

    # Global App State
    state = {
        "highlight": None,
        "step_primary": None,
        "step_aspects": {},
        "selected_step": None,
        "selected_house": None,
        "rp_data": [],
        "houses_data": [],
        "planets_data": [],
        "planets_deg": {},
        "planets_lords": {},
        "cusps_lords": [],
        "mahadashas": [],
        "expanded_nodes": set(),
        "chart_dt": datetime.now(),
    }

    rp_table_container = ft.Column()
    houses_table_container = ft.Column()
    planets_table_container = ft.Column()
    four_step_container = ft.Column()
    vimshottari_container = ft.Column()

    def normalize_token(text):
        return text.replace(" (R)", "").strip()

    def on_word_tap(raw_word):
        token = normalize_token(raw_word)
        if not token or token == "-":
            return
        state["step_primary"] = None
        state["step_aspects"] = {}
        state["selected_step"] = None
        state["selected_house"] = None

        if state["highlight"] == token:
            state["highlight"] = None
            selected_info.value = "Highlight cleared."
        else:
            state["highlight"] = token
            selected_info.value = f"Highlighted: {token} (Tap again to clear)"
        render_all()
        page.update()

    def make_cell(text, is_header=False, width=None):
        dark = is_dark_active()
        token = normalize_token(text)
        tokens_in_cell = [t.strip() for t in token.split(",")]

        is_word_hl = (not is_header) and (state["highlight"] is not None) and (state["highlight"] in tokens_in_cell)
        is_step_pri = (not is_header) and (state["step_primary"] is not None) and (token == state["step_primary"])
        is_step_asp = (not is_header) and (token in state["step_aspects"])

        if is_step_pri:
            bg_color = ft.Colors.GREEN_600 if dark else ft.Colors.GREEN_400
            txt_color = ft.Colors.WHITE
        elif is_step_asp:
            bg_color = ft.Colors.BLUE_800 if dark else ft.Colors.LIGHT_BLUE_200
            txt_color = ft.Colors.WHITE if dark else ft.Colors.INDIGO_900
        elif is_word_hl:
            bg_color = ft.Colors.AMBER_600 if dark else ft.Colors.AMBER_300
            txt_color = ft.Colors.BLACK
        elif is_header:
            bg_color = ft.Colors.INDIGO_900 if dark else ft.Colors.INDIGO_100
            txt_color = ft.Colors.INDIGO_100 if dark else ft.Colors.INDIGO_900
        else:
            bg_color = ft.Colors.TRANSPARENT
            if "(R)" in text:
                txt_color = ft.Colors.RED_300 if dark else ft.Colors.RED_700
            elif text == "True":
                txt_color = ft.Colors.GREEN_300 if dark else ft.Colors.GREEN_800
            else:
                txt_color = ft.Colors.WHITE70 if dark else ft.Colors.BLACK87

        weight = ft.FontWeight.BOLD if (is_header or is_word_hl or is_step_pri or is_step_asp or text == "True" or token.startswith("H") or len(token) == 2) else ft.FontWeight.NORMAL

        return ft.Container(
            content=ft.Text(text, size=11, weight=weight, color=txt_color, text_align=ft.TextAlign.CENTER),
            bgcolor=bg_color,
            padding=ft.padding.symmetric(horizontal=3, vertical=5),
            border_radius=4,
            width=width,
            on_click=(lambda e, w=text: on_word_tap(w)) if not is_header else None,
        )

    # --- SUNIL GONDHALEKAR 4-STEP LOGIC ---
    def apply_4step_highlight():
        step = state["selected_step"]
        h_num = state["selected_house"]
        if not step or not h_num or not state["cusps_lords"]:
            return

        _, _, csl, _, _ = state["cusps_lords"][h_num - 1]
        csl_stl = state["planets_lords"][csl][1]
        csl_sbl = state["planets_lords"][csl][2]
        csl_sbl_stl = state["planets_lords"][csl_sbl][1]

        if step == 1:
            target = csl
            desc = f"Step 1 (CSL of H{h_num}): {target}"
        elif step == 2:
            target = csl_stl
            desc = f"Step 2 (Star Lord of CSL {csl}): {target}"
        elif step == 3:
            target = csl_sbl
            desc = f"Step 3 (Sub Lord of CSL {csl}): {target}"
        else:
            target = csl_sbl_stl
            desc = f"Step 4 (Star Lord of Sub {csl_sbl}): {target}"

        aspects = get_western_aspects(target, state["planets_deg"], orb=3.5)
        state["highlight"] = None
        state["step_primary"] = target
        state["step_aspects"] = aspects

        asp_str = ", ".join([f"{p} ({a})" for p, a in aspects.items()]) if aspects else "None"
        selected_info.value = f"{desc} [Green] | Aspects: {asp_str} [Blue]"

    def on_step_click(step_num):
        state["selected_step"] = step_num
        if state["selected_house"] is None:
            state["selected_house"] = 1
        apply_4step_highlight()
        render_all()
        page.update()

    def on_house_btn_click(h_num):
        state["selected_house"] = h_num
        if state["selected_step"] is None:
            state["selected_step"] = 1
        apply_4step_highlight()
        render_all()
        page.update()

    def render_4step_panel():
        if not state["houses_data"]:
            return
        dark = is_dark_active()

        step_btns = []
        for s in range(1, 5):
            is_sel = (state["selected_step"] == s)
            step_btns.append(
                ft.ElevatedButton(
                    text=f"Step {s}",
                    bgcolor=ft.Colors.GREEN_700 if is_sel else (ft.Colors.GREY_800 if dark else ft.Colors.BLUE_GREY_100),
                    color=ft.Colors.WHITE if (is_sel or dark) else ft.Colors.BLACK87,
                    on_click=lambda e, sn=s: on_step_click(sn),
                    style=ft.ButtonStyle(padding=ft.padding.symmetric(horizontal=10, vertical=6)),
                )
            )

        house_btns_row1 = []
        house_btns_row2 = []
        for h in range(1, 13):
            is_sel = (state["selected_house"] == h)
            btn = ft.ElevatedButton(
                text=f"{h}",
                width=46,
                height=34,
                bgcolor=ft.Colors.INDIGO_600 if is_sel else (ft.Colors.GREY_900 if dark else ft.Colors.INDIGO_50),
                color=ft.Colors.WHITE if (is_sel or dark) else ft.Colors.INDIGO_900,
                on_click=lambda e, hn=h: on_house_btn_click(hn),
                style=ft.ButtonStyle(padding=0),
            )
            if h <= 6:
                house_btns_row1.append(btn)
            else:
                house_btns_row2.append(btn)

        four_step_container.controls = [
            ft.Divider(height=12),
            ft.Text("4. Sunil Gondhalekar 4-Step Theory (CSL & Aspects)", size=15, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_300 if dark else ft.Colors.GREEN_900),
            ft.Text("Select Step (1-4) & House (1-12) to highlight CSL step planet & Conj/Opp/Trin/Squ/Sext:", size=11, color=ft.Colors.GREY_400 if dark else ft.Colors.GREY_700),
            ft.Row(step_btns, spacing=6, wrap=True),
            ft.Row(house_btns_row1, spacing=4),
            ft.Row(house_btns_row2, spacing=4),
        ]

    # --- VIMSHOTTARI DBASP EXPANDABLE TREE ---
    def toggle_dasha_node(node_key):
        if node_key in state["expanded_nodes"]:
            to_remove = [k for k in state["expanded_nodes"] if k == node_key or k.startswith(node_key + ">")]
            for k in to_remove:
                state["expanded_nodes"].remove(k)
        else:
            state["expanded_nodes"].add(node_key)
        render_vimshottari()
        page.update()

    def build_dasha_level_ui(periods, level_idx, parent_key, prefix_lords):
        dark = is_dark_active()
        level_names = ["Dasha", "Bhukti", "Antara", "Sookshma", "Prana"]
        level_colors = (
            [ft.Colors.INDIGO_200, ft.Colors.TEAL_200, ft.Colors.PURPLE_200, ft.Colors.AMBER_200, ft.Colors.BLUE_GREY_200]
            if dark else
            [ft.Colors.INDIGO_900, ft.Colors.TEAL_800, ft.Colors.DEEP_PURPLE_700, ft.Colors.BROWN_700, ft.Colors.BLUE_GREY_800]
        )
        widgets = []
        now_dt = state["chart_dt"]

        for p in periods:
            node_key = f"{parent_key}>{p['lord']}" if parent_key else p["lord"]
            is_expanded = node_key in state["expanded_nodes"]
            is_running = (p["start"] <= now_dt <= p["end"])
            can_expand = (level_idx < 4)

            fmt = "%d-%b-%Y" if level_idx <= 1 else ("%d-%b-%y %H:%M" if level_idx == 2 else "%d-%b %H:%M:%S")
            date_range = f"{p['start'].strftime(fmt)}  →  {p['end'].strftime(fmt)}"
            chain_label = "-".join(prefix_lords + [p["lord"]])
            icon_char = ("▼ " if is_expanded else "▶ ") if can_expand else "• "

            if is_running:
                card_bg = "#332B00" if dark else ft.Colors.YELLOW_100
                card_border = ft.Colors.AMBER_600 if dark else ft.Colors.AMBER_400
            else:
                card_bg = ("#181818" if level_idx == 0 else "#101010") if dark else (ft.Colors.GREY_100 if level_idx == 0 else ft.Colors.WHITE)
                card_border = ft.Colors.GREY_800 if dark else ft.Colors.GREY_300

            row_card = ft.Container(
                content=ft.Row(
                    [
                        ft.Text(f"{icon_char}{chain_label} ({level_names[level_idx][0]})", size=12, weight=ft.FontWeight.BOLD, color=level_colors[level_idx]),
                        ft.Text(date_range, size=11, color=ft.Colors.WHITE70 if dark else ft.Colors.BLACK87),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                bgcolor=card_bg,
                border=ft.border.all(1, card_border),
                border_radius=5,
                padding=ft.padding.symmetric(horizontal=8, vertical=6),
                margin=ft.margin.only(left=level_idx * 12, top=2, bottom=2),
                on_click=(lambda e, nk=node_key: toggle_dasha_node(nk)) if can_expand else None,
            )
            widgets.append(row_card)

            if is_expanded and can_expand:
                sub_periods = generate_sub_periods(p["start"], p["days"], p["lord_idx"])
                widgets.extend(build_dasha_level_ui(sub_periods, level_idx + 1, node_key, prefix_lords + [p["lord"]]))

        return widgets

    def render_vimshottari():
        if not state["mahadashas"]:
            return
        dark = is_dark_active()
        tree_controls = build_dasha_level_ui(state["mahadashas"], 0, "", [])
        vimshottari_container.controls = [
            ft.Divider(height=15),
            ft.Text("5. Vimshottari Dasha (Tap to Expand/Collapse DBASP)", size=15, weight=ft.FontWeight.BOLD, color=ft.Colors.PURPLE_200 if dark else ft.Colors.DEEP_PURPLE_800),
            ft.Text("Levels: Dasha (D) > Bhukti (B) > Antara (A) > Sookshma (S) > Prana (P)", size=11, color=ft.Colors.GREY_400 if dark else ft.Colors.GREY_700),
            ft.Column(tree_controls, spacing=2),
        ]

    # --- RENDER TABLES ---
    def render_tables():
        if not state["houses_data"] or not state["planets_data"]:
            return
        dark = is_dark_active()
        row_border_color = ft.Colors.GREY_800 if dark else ft.Colors.GREY_300

        # 1. Ruling Planets
        rp_headers = ["Factor", "SGL", "STL", "SBL", "SSL"]
        rp_widths = [85, 42, 42, 42, 42]
        rp_rows = [ft.Row([make_cell(h, True, w) for h, w in zip(rp_headers, rp_widths)], spacing=2)]
        for row in state["rp_data"]:
            rp_rows.append(
                ft.Container(
                    content=ft.Row([make_cell(val, False, w) for val, w in zip(row, rp_widths)], spacing=2),
                    border=ft.border.only(bottom=ft.BorderSide(1, row_border_color))
                )
            )
        rp_table_container.controls = [
            ft.Text("1. Ruling Planets (RP)", size=15, weight=ft.FontWeight.BOLD, color=ft.Colors.TEAL_200 if dark else ft.Colors.TEAL_800),
            ft.Row([ft.Column(rp_rows, spacing=0)], scroll=ft.ScrollMode.ALWAYS),
            ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
        ]

        # 2. Placidus Houses
        h_headers = ["House", "Sign", "Degree", "SGL", "STL", "SBL", "SSL", "SSSL"]
        h_widths = [48, 42, 74, 38, 38, 38, 38, 38]
        h_rows = [ft.Row([make_cell(h, True, w) for h, w in zip(h_headers, h_widths)], spacing=2)]
        for row in state["houses_data"]:
            h_rows.append(
                ft.Container(
                    content=ft.Row([make_cell(val, False, w) for val, w in zip(row, h_widths)], spacing=2),
                    border=ft.border.only(bottom=ft.BorderSide(1, row_border_color))
                )
            )
        houses_table_container.controls = [
            ft.Text("2. Placidus Houses (New KP Ayanamsa)", size=15, weight=ft.FontWeight.BOLD, color=ft.Colors.INDIGO_200 if dark else ft.Colors.INDIGO_800),
            ft.Row([ft.Column(h_rows, spacing=0)], scroll=ft.ScrollMode.ALWAYS),
        ]

        # 3. Planets Positions
        p_headers = ["Planet", "Occ", "Position", "Sign", "PS", "Own(U)", "Own(T)", "SGL", "STL", "SBL", "SSL", "SSSL"]
        p_widths = [54, 42, 74, 42, 42, 68, 68, 38, 38, 38, 38, 38]
        p_rows = [ft.Row([make_cell(h, True, w) for h, w in zip(p_headers, p_widths)], spacing=2)]
        for row in state["planets_data"]:
            p_rows.append(
                ft.Container(
                    content=ft.Row([make_cell(val, False, w) for val, w in zip(row, p_widths)], spacing=2),
                    border=ft.border.only(bottom=ft.BorderSide(1, row_border_color))
                )
            )
        planets_table_container.controls = [
            ft.Divider(height=12, color=ft.Colors.TRANSPARENT),
            ft.Text("3. Planets Positions (PS = Positional Status, Own U/T)", size=15, weight=ft.FontWeight.BOLD, color=ft.Colors.INDIGO_200 if dark else ft.Colors.INDIGO_800),
            ft.Row([ft.Column(p_rows, spacing=0)], scroll=ft.ScrollMode.ALWAYS),
        ]

    def render_all():
        render_tables()
        render_4step_panel()
        render_vimshottari()

    def calculate_chart(e):
        try:
            lat = float(lat_input.value.strip())
            lon = float(lon_input.value.strip())
            dt_str = f"{date_input.value.strip()} {time_input.value.strip()}"
            dt_ist = datetime.strptime(dt_str, "%Y-%m-%d %H:%M:%S")
            dt_utc = dt_ist - timedelta(hours=5, minutes=30)

            jd_ut = get_julian_day(dt_utc)
            delta_t = get_delta_t(dt_utc.year + (dt_utc.month - 1) / 12.0)
            jd_tt = jd_ut + (delta_t / 86400.0)

            ayanamsa, d_psi = get_new_kp_ayanamsa(jd_tt)
            cusps = calc_placidus_cusps(jd_ut, jd_tt, lat, lon, ayanamsa, d_psi)
            planets = get_planets_with_retrograde(jd_tt, ayanamsa, d_psi)

            occupied_houses = set()
            occupied_star_lords = set()
            planets_deg_map = {}
            planets_lords_map = {}
            planet_occ_map = {}

            for p_name, (p_deg, _) in planets.items():
                h_loc = get_house_for_planet(p_deg, cusps)
                s_name, sgl, stl, sbl, ssl, sssl = get_kp_lords_5(p_deg)
                occupied_houses.add(h_loc)
                occupied_star_lords.add(stl)
                planets_deg_map[p_name] = p_deg
                planets_lords_map[p_name] = (sgl, stl, sbl, ssl, sssl)
                planet_occ_map[p_name] = h_loc

            houses_list = []
            cusps_lords_list = []
            house_owners = {p: [] for p in planets.keys()}

            for i, c_deg in enumerate(cusps):
                h_label = f"H{i+1}"
                s_name, sgl, stl, sbl, ssl, sssl = get_kp_lords_5(c_deg)
                houses_list.append([h_label, s_name, format_dms_only(c_deg), sgl, stl, sbl, ssl, sssl])
                cusps_lords_list.append((sgl, stl, sbl, ssl, sssl))
                if sgl in house_owners:
                    house_owners[sgl].append(h_label)

            planets_list = []
            for p_name, (p_deg, is_retro) in planets.items():
                h_loc = planet_occ_map[p_name]
                s_name = SIGNS[int(norm360(p_deg) // 30)]
                sgl, stl, sbl, ssl, sssl = planets_lords_map[p_name]

                ps_val = "True" if (p_name not in occupied_star_lords) else "-"

                owned = house_owners.get(p_name, [])
                own_u = [h for h in owned if h not in occupied_houses]
                own_t = [h for h in owned if h in occupied_houses]
                own_u_str = ", ".join(own_u) if own_u else "-"
                own_t_str = ", ".join(own_t) if own_t else "-"

                display_name = f"{p_name} (R)" if (is_retro and p_name not in ["Ra", "Ke"]) else p_name
                planets_list.append([
                    display_name, h_loc, format_dms_only(p_deg), s_name,
                    ps_val, own_u_str, own_t_str,
                    sgl, stl, sbl, ssl, sssl
                ])

            day_lord = get_day_lord(dt_ist)
            _, asc_sgl, asc_stl, asc_sbl, asc_ssl, _ = get_kp_lords_5(cusps[0])
            _, mo_sgl, mo_stl, mo_sbl, mo_ssl, _ = get_kp_lords_5(planets["Mo"][0])

            rp_list = [
                ["Day Lord", day_lord, "-", "-", "-"],
                ["Moon", mo_sgl, mo_stl, mo_sbl, mo_ssl],
                ["Ascendant", asc_sgl, asc_stl, asc_sbl, asc_ssl],
            ]

            state["rp_data"] = rp_list
            state["houses_data"] = houses_list
            state["planets_data"] = planets_list
            state["planets_deg"] = planets_deg_map
            state["planets_lords"] = planets_lords_map
            state["cusps_lords"] = cusps_lords_list
            state["mahadashas"] = get_mahadashas(planets["Mo"][0], dt_ist)
            state["chart_dt"] = dt_ist
            state["expanded_nodes"] = set()
            state["highlight"] = None
            state["step_primary"] = None
            state["step_aspects"] = {}
            state["selected_step"] = None
            state["selected_house"] = None

            ayan_d = int(ayanamsa)
            ayan_m = int((ayanamsa - ayan_d) * 60)
            ayan_s = int(round((((ayanamsa - ayan_d) * 60) - ayan_m) * 60))
            status_text.value = f"New KP Ayanamsa: {ayan_d:02d}°{ayan_m:02d}'{ayan_s:02d}\" | {city_dropdown.value}"
            selected_info.value = "Tap any word to highlight, or select 4-Step Theory & Vimshottari DBASP below."

            render_all()
            page.update()

        except Exception as ex:
            status_text.value = f"Input Error: {str(ex)} (Use YYYY-MM-DD and HH:MM:SS)"
            page.update()

    go_btn = ft.ElevatedButton(
        text="Go to Houses and Planets",
        icon=ft.Icons.CALCULATE,
        bgcolor=ft.Colors.INDIGO_700,
        color=ft.Colors.WHITE,
        on_click=calculate_chart,
        width=260,
        height=45
    )

    apply_theme_colors()

    page.add(
        app_title,
        ft.Container(content=theme_selector, alignment=ft.alignment.center, padding=ft.padding.only(bottom=4)),
        city_dropdown,
        ft.Row([lat_input, lon_input], spacing=8),
        ft.Row([date_input, time_input], spacing=8),
        ft.Container(content=go_btn, alignment=ft.alignment.center, padding=ft.padding.symmetric(vertical=6)),
        status_text,
        selected_info,
        ft.Divider(),
        rp_table_container,
        houses_table_container,
        planets_table_container,
        four_step_container,
        vimshottari_container,
    )

ft.app(target=main)
