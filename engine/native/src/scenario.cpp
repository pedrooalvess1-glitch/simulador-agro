// scenario.cpp — reference scenario without a crop (see scenario.hpp).
#include "agro/scenario.hpp"

#include <charconv>
#include <cmath>
#include <cstdio>
#include <optional>
#include <system_error>

#include "agro/hash.hpp"
#include "agro/sha256.hpp"

namespace agro::scenario {

namespace {

std::string located(const std::string& source, int line, const std::string& reason) {
  return line > 0 ? source + ":" + std::to_string(line) + ": " + reason : source + ": " + reason;
}

// ------------------------------------------------------------------------- text helpers
std::string_view trim(std::string_view s) {
  std::size_t b = 0, e = s.size();
  while (b < e && (s[b] == ' ' || s[b] == '\t')) ++b;
  while (e > b && (s[e - 1] == ' ' || s[e - 1] == '\t')) --e;
  return s.substr(b, e - b);
}

// Splits into physical lines (LF), drops one trailing CR per line and a leading UTF-8 BOM.
std::vector<std::string_view> split_lines(std::string_view text) {
  if (text.size() >= 3 && static_cast<unsigned char>(text[0]) == 0xEF &&
      static_cast<unsigned char>(text[1]) == 0xBB && static_cast<unsigned char>(text[2]) == 0xBF)
    text.remove_prefix(3);
  std::vector<std::string_view> lines;
  std::size_t start = 0;
  while (start <= text.size()) {
    std::size_t end = text.find('\n', start);
    if (end == std::string_view::npos) end = text.size();
    std::string_view line = text.substr(start, end - start);
    if (!line.empty() && line.back() == '\r') line.remove_suffix(1);
    lines.push_back(line);
    if (end == text.size()) break;
    start = end + 1;
  }
  if (!lines.empty() && lines.back().empty()) lines.pop_back();  // text ending with LF
  return lines;
}

std::vector<std::string_view> split_commas(std::string_view line) {
  std::vector<std::string_view> fields;
  std::size_t start = 0;
  while (true) {
    const std::size_t end = line.find(',', start);
    if (end == std::string_view::npos) {
      fields.push_back(trim(line.substr(start)));
      return fields;
    }
    fields.push_back(trim(line.substr(start, end - start)));
    start = end + 1;
  }
}

// Whole field as a finite double, by std::from_chars (no locale).
bool parse_number(std::string_view s, double& out) {
  if (s.empty()) return false;
  double v = 0.0;
  const auto r = std::from_chars(s.data(), s.data() + s.size(), v, std::chars_format::general);
  if (r.ec != std::errc() || r.ptr != s.data() + s.size()) return false;
  if (!std::isfinite(v)) return false;
  out = v;
  return true;
}

void append_fixed(std::string& out, double v) {
  char buf[512];
  const auto r = std::to_chars(buf, buf + sizeof buf, v, std::chars_format::fixed, kDecimals);
  if (r.ec != std::errc()) throw std::logic_error("scenario: value too long for the CSV");
  out.append(buf, r.ptr);
}
template <typename Int>
void append_int(std::string& out, Int v) {
  char buf[32];
  const auto r = std::to_chars(buf, buf + sizeof buf, v);
  out.append(buf, r.ptr);
}
std::string fixed_text(double v) {
  std::string s;
  append_fixed(s, v);
  return s;
}
std::string hex64(std::uint64_t v) {
  static const char digits[] = "0123456789abcdef";
  std::string s(16, '0');
  for (int i = 15; i >= 0; --i, v >>= 4) s[static_cast<std::size_t>(i)] = digits[v & 0xF];
  return s;
}

bool is_absolute_path(std::string_view p) {
  if (!p.empty() && (p[0] == '/' || p[0] == '\\')) return true;
  return p.size() >= 2 && p[1] == ':' && ((p[0] >= 'A' && p[0] <= 'Z') || (p[0] >= 'a' && p[0] <= 'z'));
}

bool is_leap(int y) { return (y % 4 == 0 && y % 100 != 0) || y % 400 == 0; }
int days_in_month(int y, int m) {
  static const int days[] = {31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31};
  return m == 2 && is_leap(y) ? 29 : days[m - 1];
}

// ------------------------------------------------------------------- scenario checking
// Range checks are the definition ranges the core models require (water.hpp, fao56.hpp),
// repeated here so that the message points to the line of the key.
// Indices into kScenarioKeys.
enum Key { kFormatKey, kName, kLat, kAlt, kArea, kDepth, kFc, kWp, kDry, kInit, kCn, kKc, kRew, kWeather,
           kWeatherSha, kStart, kEnd };
static_assert(kEnd + 1 == kScenarioKeyCount, "Key follows kScenarioKeys");

bool is_name_char(char c, bool first) {
  const bool alnum = (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9');
  return first ? alnum : alnum || c == '.' || c == '-';
}
bool is_sha256_hex(std::string_view h) {
  if (h.size() != 64) return false;
  for (char c : h)
    if (!((c >= '0' && c <= '9') || (c >= 'a' && c <= 'f'))) return false;
  return true;
}

void check_scenario(const Scenario& s) {
  auto fail = [&](int key, const std::string& reason) { throw InputError(s.source, s.lines[key], reason); };
  if (s.format != kFormat) fail(kFormatKey, "format " + std::to_string(s.format) + " is not supported (this build reads format " + std::to_string(kFormat) + ")");
  if (s.name.empty()) fail(kName, "name is empty");
  if (s.name.size() > kMaxNameLength) fail(kName, "name longer than " + std::to_string(kMaxNameLength) + " characters");
  for (std::size_t i = 0; i < s.name.size(); ++i)
    if (!is_name_char(s.name[i], i == 0)) fail(kName, "name must match [a-z0-9][a-z0-9.-]*");
  if (s.weather.empty()) fail(kWeather, "weather is empty");
  if (is_absolute_path(s.weather)) fail(kWeather, "weather must be a path relative to the scenario folder");
  if (!is_sha256_hex(s.weather_sha256)) fail(kWeatherSha, "weather_sha256 must be 64 lowercase hex digits");
  if (!is_valid_date(s.start_date)) fail(kStart, "start_date is not a valid date");
  if (!is_valid_date(s.end_date)) fail(kEnd, "end_date is not a valid date");
  if (s.end_date < s.start_date) fail(kEnd, "end_date " + format_date(s.end_date) + " is before start_date " + format_date(s.start_date));
  if (!(s.latitude_deg >= -90.0 && s.latitude_deg <= 90.0)) fail(kLat, "latitude_deg outside [-90, 90]");
  if (!(s.area_m2 > 0.0)) fail(kArea, "area_m2 must be positive");
  if (!(s.depth_m > 0.0)) fail(kDepth, "depth_m must be positive");
  if (!(s.theta_dry >= 0.0)) fail(kDry, "theta_dry must be >= 0");
  if (!(s.theta_wp >= s.theta_dry)) fail(kWp, "need theta_dry <= theta_wp");
  if (!(s.theta_fc > s.theta_wp)) fail(kFc, "need theta_wp < theta_fc");
  if (!(s.theta_fc <= 1.0)) fail(kFc, "theta_fc must be <= 1");
  if (!(s.theta_initial >= s.theta_dry && s.theta_initial <= s.theta_fc))
    fail(kInit, "theta_initial outside [theta_dry, theta_fc]");
  if (!(s.curve_number > 0.0 && s.curve_number <= 100.0)) fail(kCn, "curve_number outside (0, 100]");
  if (!(s.kc_max >= 0.0)) fail(kKc, "kc_max must be >= 0");
  const double tew = total_evaporable_water_mm(s);
  if (!(s.rew_mm >= 0.0)) fail(kRew, "rew_mm must be >= 0");
  if (!(s.rew_mm < tew))
    fail(kRew, "rew_mm must be smaller than TEW = (theta_fc - theta_dry) * depth_m * 1000 = " + fixed_text(tew) + " mm");
}

// The series must be the one the scenario names (weather_sha256), checked on the normalized bytes.
void check_weather_sha256(const Scenario& s, const std::string& sha, const std::string& weather_source) {
  if (sha != s.weather_sha256)
    throw InputError(s.source, s.lines[kWeatherSha], "weather_sha256 does not match the series " + weather_source +
                                                         " (its sha256 is " + sha + ")");
}

}  // namespace

// -------------------------------------------------------------------------------- errors
InputError::InputError(std::string source, int line, std::string reason)
    : std::runtime_error(located(source, line, reason)), source_(std::move(source)), line_(line),
      reason_(std::move(reason)) {}
BalanceError::BalanceError(std::string source, int line, std::string reason)
    : std::runtime_error(located(source, line, reason)), source_(std::move(source)), line_(line),
      reason_(std::move(reason)) {}

// --------------------------------------------------------------------------------- dates
bool operator==(const Date& a, const Date& b) { return a.year == b.year && a.month == b.month && a.day == b.day; }
bool operator<(const Date& a, const Date& b) {
  if (a.year != b.year) return a.year < b.year;
  if (a.month != b.month) return a.month < b.month;
  return a.day < b.day;
}
bool is_valid_date(const Date& d) {
  return d.year >= 1 && d.year <= 9999 && d.month >= 1 && d.month <= 12 && d.day >= 1 &&
         d.day <= days_in_month(d.year, d.month);
}

bool parse_date(std::string_view t, Date& out) {
  if (t.size() != 10 || t[4] != '-' || t[7] != '-') return false;
  for (std::size_t i = 0; i < 10; ++i)
    if (i != 4 && i != 7 && !(t[i] >= '0' && t[i] <= '9')) return false;
  auto num = [&](std::size_t a, std::size_t n) {
    int v = 0;
    for (std::size_t i = a; i < a + n; ++i) v = v * 10 + (t[i] - '0');
    return v;
  };
  Date d{num(0, 4), num(5, 2), num(8, 2)};
  if (!is_valid_date(d)) return false;
  out = d;
  return true;
}

int day_of_year(const Date& d) {
  int n = d.day;
  for (int m = 1; m < d.month; ++m) n += days_in_month(d.year, m);
  return n;
}

Date next_day(const Date& d) {
  Date n = d;
  if (++n.day > days_in_month(n.year, n.month)) {
    n.day = 1;
    if (++n.month > 12) {
      n.month = 1;
      ++n.year;
    }
  }
  return n;
}

std::string format_date(const Date& d) {
  std::string s(10, '-');
  auto put = [&](std::size_t at, int v, int n) {
    for (int i = n - 1; i >= 0; --i, v /= 10) s[at + static_cast<std::size_t>(i)] = static_cast<char>('0' + v % 10);
  };
  put(0, d.year, 4);
  put(5, d.month, 2);
  put(8, d.day, 2);
  return s;
}

// ---------------------------------------------------------------------------- provenance
std::string normalized_text(std::string_view text) {
  if (text.size() >= 3 && static_cast<unsigned char>(text[0]) == 0xEF &&
      static_cast<unsigned char>(text[1]) == 0xBB && static_cast<unsigned char>(text[2]) == 0xBF)
    text.remove_prefix(3);
  std::string out;
  out.reserve(text.size());
  for (std::size_t i = 0; i < text.size(); ++i) {
    if (text[i] == '\r' && i + 1 < text.size() && text[i + 1] == '\n') continue;  // CRLF -> LF
    out += text[i];
  }
  return out;
}
std::string text_sha256(std::string_view text) { return sha256_hex(normalized_text(text)); }

// ------------------------------------------------------------------------------ scenario
double total_evaporable_water_mm(const Scenario& s) { return (s.theta_fc - s.theta_dry) * s.depth_m * 1000.0; }
double evaporation_p(const Scenario& s) { return s.rew_mm / total_evaporable_water_mm(s); }

Scenario parse_scenario(std::string_view text, const std::string& source) {
  Scenario s;
  s.source = source;
  s.sha256 = text_sha256(text);
  double* numbers[kScenarioKeyCount] = {};
  numbers[kLat] = &s.latitude_deg;
  numbers[kAlt] = &s.altitude_m;
  numbers[kArea] = &s.area_m2;
  numbers[kDepth] = &s.depth_m;
  numbers[kFc] = &s.theta_fc;
  numbers[kWp] = &s.theta_wp;
  numbers[kDry] = &s.theta_dry;
  numbers[kInit] = &s.theta_initial;
  numbers[kCn] = &s.curve_number;
  numbers[kKc] = &s.kc_max;
  numbers[kRew] = &s.rew_mm;

  // Syntax first, so that every later message can point to a key.
  struct Entry {
    int line;
    std::string key;
    std::string_view value;
  };
  std::vector<Entry> entries;
  const std::vector<std::string_view> lines = split_lines(text);
  for (std::size_t i = 0; i < lines.size(); ++i) {
    const int ln = static_cast<int>(i) + 1;
    std::string_view line = lines[i];
    const std::size_t hash = line.find('#');
    if (hash != std::string_view::npos) line = line.substr(0, hash);
    line = trim(line);
    if (line.empty()) continue;
    const std::size_t eq = line.find('=');
    if (eq == std::string_view::npos) throw InputError(source, ln, "expected 'key = value'");
    Entry e{ln, std::string(trim(line.substr(0, eq))), trim(line.substr(eq + 1))};
    if (e.key.empty()) throw InputError(source, ln, "expected 'key = value'");
    entries.push_back(e);
  }
  // The format is checked before the keys, so a file of another format is reported as such and
  // not by its first key this build does not know.
  for (const Entry& e : entries) {
    if (e.key != kScenarioKeys[kFormatKey]) continue;
    int f = 0;
    const auto r = std::from_chars(e.value.data(), e.value.data() + e.value.size(), f);
    if (e.value.empty() || r.ec != std::errc() || r.ptr != e.value.data() + e.value.size())
      throw InputError(source, e.line, "format must be the integer " + std::to_string(kFormat) + ": '" + std::string(e.value) + "'");
    if (f != kFormat)
      throw InputError(source, e.line, "format " + std::string(e.value) + " is not supported (this build reads format " +
                                           std::to_string(kFormat) + ")");
    break;
  }
  for (const Entry& e : entries) {
    const int ln = e.line;
    const std::string_view value = e.value;
    int k = -1;
    for (int j = 0; j < kScenarioKeyCount; ++j)
      if (e.key == kScenarioKeys[j]) k = j;
    if (k < 0) throw InputError(source, ln, "unknown key '" + e.key + "'");
    if (s.lines[k] != 0)
      throw InputError(source, ln, "key '" + e.key + "' repeated (first at line " + std::to_string(s.lines[k]) + ")");
    s.lines[k] = ln;
    if (value.empty()) throw InputError(source, ln, "empty value for '" + e.key + "'");
    if (numbers[k] != nullptr) {
      if (!parse_number(value, *numbers[k]))
        throw InputError(source, ln, "value of '" + e.key + "' is not a finite number: '" + std::string(value) + "'");
    } else if (k == kFormatKey) {
      s.format = kFormat;  // value checked above
    } else if (k == kName) {
      s.name = std::string(value);
    } else if (k == kWeather) {
      s.weather = std::string(value);
    } else if (k == kWeatherSha) {
      s.weather_sha256 = std::string(value);
    } else {
      Date& d = k == kStart ? s.start_date : s.end_date;
      if (!parse_date(value, d))
        throw InputError(source, ln, "value of '" + e.key + "' is not a valid YYYY-MM-DD: '" + std::string(value) + "'");
    }
  }
  std::string missing;
  for (int j = 0; j < kScenarioKeyCount; ++j)
    if (s.lines[j] == 0) missing += (missing.empty() ? "" : ", ") + std::string(kScenarioKeys[j]);
  if (!missing.empty()) throw InputError(source, 0, "missing key(s): " + missing);
  check_scenario(s);
  return s;
}

// ------------------------------------------------------------------------------- weather
Weather parse_weather(std::string_view text, const std::string& source) {
  enum Col { kDate, kPr, kTmax, kTmin, kRs, kRh, kU2, kEto, kColCount };
  static const char* const names[kColCount] = {"date", "pr", "Tmax", "Tmin", "Rs", "RH", "u2", "ETo"};
  Weather w;
  w.source = source;
  w.sha256 = text_sha256(text);
  const std::vector<std::string_view> lines = split_lines(text);
  std::vector<int> column_of;  // header position -> Col
  int header_line = 0;
  for (std::size_t i = 0; i < lines.size(); ++i) {
    const int ln = static_cast<int>(i) + 1;
    const std::string_view line = trim(lines[i]);
    if (line.empty() || line[0] == '#') continue;
    const std::vector<std::string_view> fields = split_commas(line);
    if (header_line == 0) {
      header_line = ln;
      int seen[kColCount] = {};
      for (std::size_t f = 0; f < fields.size(); ++f) {
        int c = -1;
        for (int j = 0; j < kColCount; ++j)
          if (fields[f] == names[j]) c = j;
        if (c < 0) throw InputError(source, ln, "unknown column '" + std::string(fields[f]) + "'");
        if (seen[c]) throw InputError(source, ln, "column '" + std::string(names[c]) + "' repeated");
        seen[c] = 1;
        column_of.push_back(c);
      }
      std::string missing;
      for (int j = 0; j < kEto; ++j)
        if (!seen[j]) missing += (missing.empty() ? "" : ", ") + std::string(names[j]);
      if (!missing.empty()) throw InputError(source, ln, "missing column(s): " + missing);
      w.has_eto = seen[kEto] != 0;
      continue;
    }
    if (fields.size() != column_of.size())
      throw InputError(source, ln, "expected " + std::to_string(column_of.size()) + " fields, found " +
                                       std::to_string(fields.size()));
    WeatherDay d;
    d.line = ln;
    double* target[kColCount] = {nullptr, &d.pr_mm, &d.tmax_c, &d.tmin_c, &d.rs_mj, &d.rh_pct, &d.u2_ms, &d.eto_mm};
    for (std::size_t f = 0; f < fields.size(); ++f) {
      const int c = column_of[f];
      const std::string name = names[c];
      if (fields[f].empty()) throw InputError(source, ln, "missing value in column '" + name + "'");
      if (c == kDate) {
        if (!parse_date(fields[f], d.date))
          throw InputError(source, ln, "date is not a valid YYYY-MM-DD: '" + std::string(fields[f]) + "'");
      } else if (!parse_number(fields[f], *target[c])) {
        throw InputError(source, ln, "value of '" + name + "' is not a finite number: '" + std::string(fields[f]) + "'");
      }
    }
    // Definition ranges of the variables (no agronomic limit).
    if (!(d.pr_mm >= 0.0)) throw InputError(source, ln, "pr must be >= 0");
    if (!(d.rs_mj >= 0.0)) throw InputError(source, ln, "Rs must be >= 0");
    if (!(d.u2_ms >= 0.0)) throw InputError(source, ln, "u2 must be >= 0");
    if (!(d.rh_pct >= 0.0 && d.rh_pct <= 100.0)) throw InputError(source, ln, "RH outside [0, 100]");
    if (!(d.tmax_c >= d.tmin_c)) throw InputError(source, ln, "Tmax smaller than Tmin");
    if (!w.days.empty()) {
      const Date expected = next_day(w.days.back().date);
      if (!(d.date == expected))
        throw InputError(source, ln, "date " + format_date(d.date) + " does not follow " +
                                         format_date(w.days.back().date) + " (expected " + format_date(expected) + ")");
    }
    w.days.push_back(d);
  }
  if (header_line == 0) throw InputError(source, 0, "no header");
  if (w.days.empty()) throw InputError(source, 0, "no daily rows");
  return w;
}

// ----------------------------------------------------------------------------------- run
Result run(const Scenario& s, const Weather& w) {
  check_scenario(s);
  if (w.days.empty()) throw InputError(w.source, 0, "no daily rows");
  check_weather_sha256(s, w.sha256, w.source);
  // Interval to run. The series has consecutive dates, so both ends are searched once.
  std::size_t first = w.days.size(), last = w.days.size();
  for (std::size_t i = 0; i < w.days.size(); ++i) {
    if (w.days[i].date == s.start_date) first = i;
    if (w.days[i].date == s.end_date) last = i;
  }
  const std::string span = " is not in the series " + w.source + " (" + format_date(w.days.front().date) + " to " +
                           format_date(w.days.back().date) + ")";
  if (first == w.days.size()) throw InputError(s.source, s.lines[kStart], "start_date " + format_date(s.start_date) + span);
  if (last == w.days.size()) throw InputError(s.source, s.lines[kEnd], "end_date " + format_date(s.end_date) + span);
  const double p = evaporation_p(s);
  const water::CellSoil soil{s.area_m2, s.depth_m, s.theta_fc, s.theta_wp, s.theta_dry, s.curve_number};
  std::optional<water::SingleLayer> holder;  // constructed in a try block, used outside it
  try {
    holder.emplace(std::vector<water::CellSoil>{soil}, std::vector<double>{s.theta_initial});
  } catch (const std::exception& e) {
    throw InputError(s.source, 0, std::string("the water balance refuses the soil: ") + e.what());
  }
  water::SingleLayer& layer = *holder;
  const fao56::Site site{fao56::deg_to_rad(s.latitude_deg), s.altitude_m};
  const double ml_per_mm = water::mm_to_ml(1.0, s.area_m2);
  const double layer_ml = s.depth_m * s.area_m2 * 1.0e6;  // m3 -> mL

  Result r;
  r.initial_storage_ml = layer.storage(0);
  r.days.reserve(last - first + 1);
  for (std::size_t i = first; i <= last; ++i) {
    const WeatherDay& d = w.days[i];
    const std::string when = format_date(d.date) + ": ";
    DayRow row;
    row.weather = d;
    row.doy = day_of_year(d.date);
    row.ea_kpa = fao56::ea_from_rh_mean(d.tmax_c, d.tmin_c, d.rh_pct);                       // Eq. 19
    row.et0 = fao56::et0_day(site, fao56::DailyWeather{row.doy, d.tmax_c, d.tmin_c, row.ea_kpa, d.u2_ms, d.rs_mj, 0.0});
    row.e_pot_mm = s.kc_max * row.et0.et0;  // Ke = Kr Kc max applied by the sink (Eqs. 71, 72, 77)
    if (!(row.e_pot_mm >= 0.0))
      throw BalanceError(w.source, d.line, when + "potential evaporation " + fixed_text(row.e_pot_mm) +
                                               " mm is negative or undefined; the one-layer balance has no condensation");
    std::vector<water::CellDay> out;
    try {
      out = layer.step_day({d.pr_mm}, {{water::Claim{water::Sink::kEvaporation, row.e_pot_mm, p}}});
    } catch (const std::exception& e) {
      throw BalanceError(w.source, d.line, when + e.what());
    }
    row.water = out.at(0);
    const water::CellDay& c = row.water;
    const std::int64_t expected_end = c.storage_start + c.rain - c.runoff + c.applied - c.evaporation -
                                      c.transpiration - c.drainage;
    const std::int64_t previous_end = r.days.empty() ? r.initial_storage_ml : r.days.back().water.storage_end;
    if (c.storage_end != expected_end || c.storage_end != layer.storage(0) || c.storage_start != previous_end)
      throw BalanceError(w.source, d.line, when + "the daily water books of the cell do not close");
    row.kr = c.reduction.at(0);
    row.evaporation_mm = static_cast<double>(c.evaporation) / ml_per_mm;
    row.runoff_mm = static_cast<double>(c.runoff) / ml_per_mm;
    row.drainage_mm = static_cast<double>(c.drainage) / ml_per_mm;
    row.storage_mm = static_cast<double>(c.storage_end) / ml_per_mm;
    row.theta = static_cast<double>(c.storage_end) / layer_ml;
    r.days.push_back(std::move(row));
  }
  Fnv1a64 h;
  layer.hash_into(h);
  r.ledger_hash = h.value();
  return r;
}

std::string to_csv(const Scenario& s, const Weather& w, const Result& r) {
  // Provenance is part of format 1: objects built in code without the hashes are refused.
  if (s.sha256.empty() || w.sha256.empty())
    throw std::logic_error("scenario: to_csv needs scenario_sha256 and weather_sha256 (objects from parse_scenario and parse_weather)");
  std::string out;
  out.reserve(r.days.size() * 320 + 512);
  for (int i = 0; i < kCsvColumnCount; ++i) {
    if (i) out += ',';
    out += kCsvColumns[i];
  }
  out += '\n';
  for (const DayRow& d : r.days) {
    const WeatherDay& x = d.weather;
    out += format_date(x.date);
    out += ',';
    append_int(out, d.doy);
    const double reals[] = {x.pr_mm,     x.tmax_c,    x.tmin_c,      x.rs_mj, x.rh_pct, x.u2_ms,
                            d.ea_kpa,    d.et0.sun.ra, d.et0.rso,    d.et0.rn, d.et0.et0};
    for (double v : reals) {
      out += ',';
      append_fixed(out, v);
    }
    out += ',';
    if (w.has_eto) append_fixed(out, x.eto_mm);
    const double reals2[] = {d.e_pot_mm, d.kr, d.evaporation_mm, d.runoff_mm, d.drainage_mm, d.storage_mm, d.theta};
    for (double v : reals2) {
      out += ',';
      append_fixed(out, v);
    }
    const std::int64_t ints[] = {d.water.rain, d.water.runoff, d.water.evaporation, d.water.drainage, d.water.storage_end};
    for (std::int64_t v : ints) {
      out += ',';
      append_int(out, v);
    }
    out += '\n';
  }
  const std::string values[] = {std::to_string(kFormat), s.name, s.sha256, w.sha256, hex64(r.ledger_hash)};
  static_assert(sizeof values / sizeof values[0] == kCsvFooterCount, "one value per footer key");
  for (int i = 0; i < kCsvFooterCount; ++i)
    out += std::string("# ") + kCsvFooter[i] + " = " + values[i] + "\n";
  return out;
}

// --------------------------------------------------------------------------------- files
std::string read_file(const std::string& path) {
  std::FILE* f = std::fopen(path.c_str(), "rb");
  if (f == nullptr) throw InputError(path, 0, "cannot open the file");
  std::string data;
  char buf[65536];
  std::size_t n = 0;
  while ((n = std::fread(buf, 1, sizeof buf, f)) > 0) data.append(buf, n);
  const bool failed = std::ferror(f) != 0;
  std::fclose(f);
  if (failed) throw InputError(path, 0, "cannot read the file");
  return data;
}

std::string resolve_weather_path(const std::string& scenario_path, const std::string& weather) {
  const std::size_t slash = scenario_path.find_last_of("/\\");
  if (slash == std::string::npos) return weather;
  return scenario_path.substr(0, slash + 1) + weather;
}

std::string run_text(std::string_view scenario_text, const std::string& scenario_source, std::string_view weather_text,
                     const std::string& weather_source) {
  const Scenario s = parse_scenario(scenario_text, scenario_source);
  // The hash is checked before the series is parsed, so a wrong file is reported as a wrong file
  // and not by its first syntax error.
  check_weather_sha256(s, text_sha256(weather_text), weather_source);
  const Weather w = parse_weather(weather_text, weather_source);
  return to_csv(s, w, run(s, w));
}

std::string run_file(const std::string& scenario_path) {
  const std::string scenario_text = read_file(scenario_path);
  const Scenario s = parse_scenario(scenario_text, scenario_path);
  const std::string weather_path = resolve_weather_path(scenario_path, s.weather);
  return run_text(scenario_text, scenario_path, read_file(weather_path), weather_path);
}

}  // namespace agro::scenario
