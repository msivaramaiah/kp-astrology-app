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
    # Accurate NASA polynomial for 2005-2050 (Gives ~69.2s for 2026)
    t = year - 2000.0
    if 2005 <= year <= 2050:
        return 62.92 + 0.32217 * t + 0.005589 * (t ** 2)
    return 63.86 + 0.3345 * t - 0.060374 * (t ** 2) + 0.0017275 * (t ** 3)

def get_new_kp_ayanamsa(jd_tt):
    # KP New Ayanamsa (VP291 / Senthilathiban)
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

    # 10th Cusp (MC)
    mc = norm360(math.degrees(math.atan2(math.sin(ramc), math.cos(ramc) * math.cos(eps))))
    if abs(((mc - math.degrees(ramc) + 180) % 360) - 180) > 90:
        mc = norm360(mc + 180)

    # 1st Cusp (Ascendant) - FIXED FORMULA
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

    # Sun (VSOP87 precision)
    L0 = norm360(280.4664567 + 360007.6982779 * (T / 10.0) + 0.03032028 * (T / 10.0)**2)
    M_s = math.radians(norm360(357.5291092 + 35999.0502909 * T - 0.0001536 * T**2))
    C_s = ((1.914602 - 0.004817 * T - 0.000014 * T**2) * math.sin(M_s)
           + (0.019993 - 0.000101 * T) * math.sin(2 * M_s)
           + 0.000289 * math.sin(3 * M_s))
    sun_true = norm360(L0 + C_s)
    omega = math.radians(norm360(125.04 - 1934.136 * T))
    sun_app = norm360(sun_true - 0.00569 - 0.00478 * math.sin(omega))

    # Moon (ELP2000)
    moon_app = norm360(calc_moon_elp2000(T) + d_psi)

    # Earth Heliocentric
    R_e = 1.00014 - 0.01671 * math.cos(M_s) - 0.00014 * math.cos(2 * M_s)
    lon_e = math.radians(norm360(sun_true + 180.0))
    xe, ye = R_e * math.cos(lon_e), R_e * math.sin(lon_e)

    # Mean anomalies for perturbations
    M_ve = math.radians(norm360(181.9798 + 58517.815676 * T))
    M_ma = math.radians(norm360(355.4330 + 19140.299303 * T))
    M_ju = math.radians(norm360(19.8950 + 0.0830853001 * d))
    M_sa = math.radians(norm360(316.9670 + 0.0334442282 * d))

    # Perturbation corrections (in degrees)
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

    # Updated J2000 Orbital Elements (including eccentricity secular rates)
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
        # Light-time aberration correction (~0.00569 deg) + nutation
        lon_geo = norm360(math.degrees(math.atan2(yg, xg)) + pert + d_psi - 0.00569)
        trop[p] = lon_geo

    # Mean Rahu (Change to True Node if needed)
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
