// scenario.hpp — reference scenario without a crop: one cell of bare soil under a daily
// weather series, run by the core models and written as a daily CSV (MAPA_DO_PROJETO, step V2).
//
// This file only wires existing models; it adds no model and no agronomic number:
//   - ea from the daily mean relative humidity, FAO-56 Eq. 19 (fao56::ea_from_rh_mean). The grid's
//     RH is treated as the RHmean of Eq. 19, (RHmax + RHmin)/2 [MODELO], to be validated in V4
//     against an INMET station. IJOC-2022-XAVIER sec. 2.2 (p. 2-3) takes the daily data from the
//     ANA and INMET APIs (642 manual and 610 automatic stations), quality control only removes
//     out-of-range values (ranges for pr, Rs, u2, Tmax and Tmin; none listed for RH; no
//     Tmax >= Tmin rule) and RH is interpolated by ADW (sec. 3.4, p. 10; Table 7, p. 11); the
//     paper does not say which daily mean the RH is. Grid version v_3.2.4 (to 2025-12-31) comes
//     from the author's page, not from the paper.
//     The paper pages cited come from the Scribd copy's headers and are pending confirmation in
//     the Wiley PDF, as the registry says.
//   - ET0 by FAO Penman-Monteith with the daily chain fao56::et0_day and G = 0 (FAO-56 Eq. 42).
//   - Potential soil evaporation E_pot = Ke * ET0 with Ke = Kr * Kc max (FAO-56 Eqs. 71 and 77
//     with Kcb = 0 and few = 1, bare soil wholly exposed and wetted). Kc max is Eq. 72 and comes
//     from the scenario; on bare soil Eq. 72 gives Kc max = 1.20 (FAO-56 ch. 7, Example 31;
//     Example 35 shows Eq. 72 with h = 0.30 m).
//   - Kr through the evaporation sink of water::SingleLayer with p = REW / TEW and
//     TEW = (theta_fc - theta_dry) * depth_m * 1000 mm. This is the form of the TEW of FAO-56
//     Eq. 73 with theta_dry in place of 0.5 theta_wp and the whole layer in place of Ze: the whole
//     layer plays the role of the evaporable layer [MODELO] (DECISOES 73; BASE_MODELOS §10, row 21).
//   - Kr comes from the water at the START of the day, before the day's rain. This is the
//     "rain late in the day" option of the notes of FAO-56 Example 35 [MODELO]; the water module
//     is not changed here.
//   - Rain = the grid's pr, split by the NRCS curve number of the core (NEH-630 ch. 10).
// Every value of the scenario (site, soil, CN, Kc max, REW) and of the weather series comes
// from the input files, which carry their own sources.
//
// Scenario file, format 1: UTF-8 text, one "key = value" per line, '#' starts a comment (whole
// line or after the value), blank lines ignored, optional UTF-8 BOM, LF or CRLF. Every key of
// kScenarioKeys is required exactly once; an unknown, repeated or missing key is an error.
//   format          integer, must be 1 (kFormat)
//   name            [a-z0-9][a-z0-9.-]*, at most 64 characters
//   latitude_deg    degrees in [-90, 90], south negative
//   altitude_m      m
//   area_m2         m2, > 0
//   depth_m         m, > 0
//   theta_fc, theta_wp, theta_dry   m3/m3, 0 <= dry <= wp < fc <= 1
//   theta_initial   m3/m3 in [theta_dry, theta_fc], at the start of start_date
//   curve_number    NRCS CN in (0, 100]
//   kc_max          >= 0, Kc max of FAO-56 Eq. 72
//   rew_mm          mm, 0 <= rew_mm < TEW
//   weather         path of the series, relative to the folder of the scenario file
//   weather_sha256  64 lowercase hex digits: SHA-256 of the series after removing a UTF-8 BOM
//                   and turning CRLF into LF. A different series is an input error.
//   start_date, end_date   YYYY-MM-DD, both present in the series, end_date >= start_date.
//                   Only this interval is run.
//
// Weather series: CSV with a header and the BR-DWGD variable names (IJOC-2022-XAVIER), in any
// order. Lines starting with '#' and blank lines are skipped; fields are trimmed of spaces and
// tabs. An unknown or repeated column is an error. Dates are consecutive without gaps. An empty
// or non-numeric value is an error.
//   column  unit                 range
//   date    YYYY-MM-DD           consecutive days
//   pr      mm/day               >= 0
//   Tmax    degC                 finite, >= Tmin; refused with exit code 2. The paper mentions
//                                no Tmax >= Tmin check [INFERÊNCIA]. Tmax and Tmin use the same
//                                IDW with altitude adjustment (sec. 3.3.3 and 3.4.1), but Table 1
//                                gives 7,912,498 Tmax and 7,926,479 Tmin values after the check,
//                                so the station set may differ by day and the order may break
//                                [INFERÊNCIA]. The mean with positive weights keeps the order only
//                                if each station has Tmax >= Tmin, which the quality control does
//                                not check [INFERÊNCIA]. The frequency is measured in V4 outside
//                                run_scenario, on the cell's series, because the executable
//                                refuses the whole series; the final rule is fixed in V4, after the
//                                frequency count and before the scenarios run
//   Tmin    degC                 finite
//   Rs      MJ m-2 day-1         >= 0
//   RH      %, daily mean        [0, 100]  (treated as RHmean [MODELO], validate in V4)
//   u2      m/s at 2 m           >= 0
//   ETo     mm/day (optional)    finite; only copied to eto_grade_mm for comparison
//
// Numbers are read with std::from_chars and written with std::to_chars in fixed notation with
// kDecimals decimals, so the CSV does not depend on the locale or on the C library.
#pragma once

#include <cstddef>
#include <cstdint>
#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>

#include "agro/fao56.hpp"
#include "agro/water.hpp"

namespace agro::scenario {

// Version of the scenario file and of the output CSV.
inline constexpr int kFormat = 1;

// Decimals of every floating-point column of the output CSV.
inline constexpr int kDecimals = 6;

// Longest accepted scenario name.
inline constexpr std::size_t kMaxNameLength = 64;

// Keys of the scenario file, in the order a generator writes them.
inline constexpr const char* kScenarioKeys[] = {
    "format",       "name",    "latitude_deg", "altitude_m", "area_m2",        "depth_m",
    "theta_fc",     "theta_wp", "theta_dry",   "theta_initial", "curve_number", "kc_max",
    "rew_mm",       "weather", "weather_sha256", "start_date", "end_date"};
inline constexpr int kScenarioKeyCount = sizeof(kScenarioKeys) / sizeof(kScenarioKeys[0]);

// Columns of the output CSV, in order. Units are in the names: mm per day or mm of storage,
// degC, MJ m-2 day-1, %, m/s, kPa, mL over the cell; kr and theta (m3/m3) have no unit.
inline constexpr const char* kCsvColumns[] = {
    "date",        "doy",          "pr_mm",          "tmax_c",     "tmin_c",      "rs_mj",
    "rh_pct",      "u2_ms",        "ea_kpa",         "ra_mj",      "rso_mj",      "rn_mj",
    "et0_mm",      "eto_grade_mm", "e_pot_mm",       "kr",         "evaporation_mm", "runoff_mm",
    "drainage_mm", "storage_mm",   "theta",          "rain_ml",    "runoff_ml",   "evaporation_ml",
    "drainage_ml", "storage_ml"};
inline constexpr int kCsvColumnCount = sizeof(kCsvColumns) / sizeof(kCsvColumns[0]);

// Footer of the output CSV, one "# key = value" line each, in this order; the last line is the
// ledger hash.
inline constexpr const char* kCsvFooter[] = {"format", "scenario", "scenario_sha256", "weather_sha256",
                                             "ledger_fnv1a64"};
inline constexpr int kCsvFooterCount = sizeof(kCsvFooter) / sizeof(kCsvFooter[0]);

// ------------------------------------------------------------------------------- errors
// Invalid input: file that cannot be read, syntax, unknown/repeated/missing key or column,
// value out of its definition range, wrong format, series that does not match weather_sha256.
// line is 1-based; 0 means the whole file.
class InputError : public std::runtime_error {
 public:
  InputError(std::string source, int line, std::string reason);
  const std::string& source() const { return source_; }
  int line() const { return line_; }
  const std::string& reason() const { return reason_; }

 private:
  std::string source_;
  int line_;
  std::string reason_;
};

// The daily water balance refused a day or its books did not close. source and line point to
// the row of the weather series of that day.
class BalanceError : public std::runtime_error {
 public:
  BalanceError(std::string source, int line, std::string reason);
  const std::string& source() const { return source_; }
  int line() const { return line_; }
  const std::string& reason() const { return reason_; }

 private:
  std::string source_;
  int line_;
  std::string reason_;
};

// -------------------------------------------------------------------------------- dates
struct Date {
  int year = 0, month = 0, day = 0;
};
bool operator==(const Date& a, const Date& b);
bool operator<(const Date& a, const Date& b);
bool is_valid_date(const Date& d);                  // proleptic Gregorian, years 1 to 9999
bool parse_date(std::string_view text, Date& out);  // strict YYYY-MM-DD
int day_of_year(const Date& d);                     // 1 to 366
Date next_day(const Date& d);
std::string format_date(const Date& d);

// ---------------------------------------------------------------------------- provenance
// Text as hashed for weather_sha256 and scenario_sha256: a leading UTF-8 BOM removed and every
// CRLF turned into LF (a lone CR stays).
std::string normalized_text(std::string_view text);
// SHA-256 of normalized_text(text), 64 lowercase hex digits.
std::string text_sha256(std::string_view text);

// ------------------------------------------------------------------------------ scenario
struct Scenario {
  int format = 0;
  std::string name;
  double latitude_deg = 0.0;   // degrees, south negative
  double altitude_m = 0.0;     // m above sea level
  double area_m2 = 0.0;        // cell area
  double depth_m = 0.0;        // layer thickness
  double theta_fc = 0.0;       // m3/m3 at field capacity
  double theta_wp = 0.0;       // m3/m3 at the wilting point
  double theta_dry = 0.0;      // m3/m3 air-dry, floor of evaporation
  double theta_initial = 0.0;  // m3/m3 at the start of start_date
  double curve_number = 0.0;   // NRCS CN of bare soil
  double kc_max = 0.0;         // Kc max of FAO-56 Eq. 72, from the scenario
  double rew_mm = 0.0;         // readily evaporable water, mm
  std::string weather;         // path relative to the scenario folder
  std::string weather_sha256;  // expected text_sha256 of the series
  Date start_date, end_date;   // interval run, both inclusive
  std::string source;          // name of the scenario file, for messages
  std::string sha256;          // text_sha256 of the scenario file (empty when built in code)
  int lines[kScenarioKeyCount] = {};  // line of each key in the file (0 when built in code)
};

// Parses and checks a scenario file. Throws InputError.
Scenario parse_scenario(std::string_view text, const std::string& source);

// TEW = (theta_fc - theta_dry) * depth_m * 1000, mm (whole layer as evaporable layer [MODELO]).
double total_evaporable_water_mm(const Scenario& s);
// p of the evaporation sink = REW / TEW.
double evaporation_p(const Scenario& s);

// ------------------------------------------------------------------------------- weather
struct WeatherDay {
  Date date;
  int line = 0;  // line of the row in the CSV
  double pr_mm = 0.0, tmax_c = 0.0, tmin_c = 0.0, rs_mj = 0.0, rh_pct = 0.0, u2_ms = 0.0;
  double eto_mm = 0.0;  // ETo of the grid, only when Weather::has_eto
};
struct Weather {
  std::string source;
  std::string sha256;  // text_sha256 of the parsed text
  bool has_eto = false;
  std::vector<WeatherDay> days;
};

// Parses and checks a daily weather CSV. Throws InputError.
Weather parse_weather(std::string_view text, const std::string& source);

// ----------------------------------------------------------------------------------- run
struct DayRow {
  WeatherDay weather;
  int doy = 0;
  double ea_kpa = 0.0;
  fao56::Et0Day et0{};
  double e_pot_mm = 0.0;  // kc_max * ET0
  double kr = 0.0;        // reduction of the evaporation sink
  water::CellDay water;   // integer books of the day, mL
  double evaporation_mm = 0.0, runoff_mm = 0.0, drainage_mm = 0.0, storage_mm = 0.0, theta = 0.0;
};
struct Result {
  std::vector<DayRow> days;
  std::int64_t initial_storage_ml = 0;
  std::uint64_t ledger_hash = 0;  // FNV-1a of the water ledger after the last day
};

// Runs the days from start_date to end_date. Throws InputError when the series does not match
// weather_sha256, when the interval is not in the series or for scenario values the water
// balance refuses, and BalanceError when a day fails.
Result run(const Scenario& s, const Weather& w);

// Writes the CSV: header, one row per day, then the kCsvFooter lines "# key = value". Lines end
// with LF. Both provenance hashes are required: a Scenario or Weather built in code with an empty
// sha256 is refused with std::logic_error (an internal error, exit code 4 in run_scenario).
std::string to_csv(const Scenario& s, const Weather& w, const Result& r);

// ------------------------------------------------------------------------------- files
// Reads a whole file as bytes. Throws InputError(path, 0, ...).
std::string read_file(const std::string& path);
// Path of the weather file: the folder of scenario_path ('/' or '\\') followed by weather.
std::string resolve_weather_path(const std::string& scenario_path, const std::string& weather);
// Parses the scenario, checks text_sha256(weather_text) against weather_sha256 BEFORE parsing the
// series, parses and runs it and returns the CSV. Sources name the texts in messages.
std::string run_text(std::string_view scenario_text, const std::string& scenario_source, std::string_view weather_text,
                     const std::string& weather_source);
// Reads the scenario and its weather series from files and calls run_text.
std::string run_file(const std::string& scenario_path);

}  // namespace agro::scenario
