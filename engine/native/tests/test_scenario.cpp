// test_scenario.cpp — reference scenario without a crop: wiring of the FAO-56 daily chain and
// of the one-layer water balance, daily books, CSV format and a fixed CSV hash.
//
// The model equations are tested in test_fao56.cpp and test_water.cpp against the published
// examples (FAO-1998-FAO56, NRCS-2004-NEH630-CH10). Here every number is a synthetic test
// value with no agronomic meaning. The example scenario and its 30-day series are embedded
// byte for byte from tests/data/ (the CI Windows job builds the tests without the data files).
#include <charconv>
#include <clocale>
#include <cstdint>
#include <string>
#include <string_view>
#include <vector>

#include "agro/fao56.hpp"
#include "agro/hash.hpp"
#include "agro/scenario.hpp"
#include "agro/sha256.hpp"
#include "agro/water.hpp"
#include "mini_test.hpp"

using namespace agro;
using namespace agro::scenario;

namespace {

// tests/data/sintetico.cenario
const char* const kExampleScenario = R"__(# dados sintéticos de teste, sem fonte
# Cenário sem cultura de exemplo do run_scenario. Nenhum valor tem significado agronômico.
format = 1
name = sintetico
latitude_deg = -10.0
altitude_m = 400.0
area_m2 = 1.0
depth_m = 0.25
theta_fc = 0.30
theta_wp = 0.15
theta_dry = 0.06
theta_initial = 0.27
curve_number = 80.0
kc_max = 1.2
rew_mm = 9.0
weather = sintetico_clima.csv
weather_sha256 = fbe519e7de47d77003d6badb1b2ba14516d08ebba34895f4cb5e2f25d3d6b030
start_date = 2024-02-15
end_date = 2024-03-15
)__";

// tests/data/sintetico_clima.csv
const char* const kExampleWeather = R"__(# dados sintéticos de teste, sem fonte
date,pr,Tmax,Tmin,Rs,RH,u2,ETo
2024-02-15,0.0,33.5,21.5,25.0,64.0,2.0,5.3
2024-02-16,0.0,32.5,20.5,23.0,73.0,2.8,4.9
2024-02-17,4.0,31.5,19.5,15.0,92.0,1.6,4.5
2024-02-18,0.0,30.5,22.0,19.0,58.0,2.4,4.1
2024-02-19,0.0,34.0,21.0,17.0,67.0,1.2,3.7
2024-02-20,0.0,33.0,20.0,15.0,76.0,2.0,3.3
2024-02-21,0.0,32.0,19.0,26.0,85.0,2.8,2.9
2024-02-22,62.0,31.0,21.5,18.0,71.0,1.6,2.5
2024-02-23,12.5,30.0,20.5,16.0,80.0,2.4,5.3
2024-02-24,0.0,33.5,19.5,20.0,79.0,1.2,4.9
2024-02-25,0.0,32.5,22.0,18.0,55.0,2.0,4.5
2024-02-26,0.0,31.5,21.0,16.0,64.0,2.8,4.1
2024-02-27,0.0,30.5,20.0,14.0,73.0,1.6,3.7
2024-02-28,0.0,34.0,19.0,25.0,82.0,2.4,3.3
2024-02-29,25.0,33.0,21.5,17.0,68.0,1.2,2.9
2024-03-01,0.0,32.0,20.5,21.0,67.0,2.0,2.5
2024-03-02,0.0,31.0,19.5,19.0,76.0,2.8,5.3
2024-03-03,0.0,30.0,22.0,17.0,85.0,1.6,4.9
2024-03-04,0.0,33.5,21.0,15.0,61.0,2.4,4.5
2024-03-05,0.0,32.5,20.0,26.0,70.0,1.2,4.1
2024-03-06,0.0,31.5,19.0,24.0,79.0,2.0,3.7
2024-03-07,1.5,30.5,21.5,16.0,65.0,2.8,3.3
2024-03-08,0.0,34.0,20.5,20.0,64.0,1.6,2.9
2024-03-09,0.0,33.0,19.5,18.0,73.0,2.4,2.5
2024-03-10,0.0,32.0,22.0,16.0,82.0,1.2,5.3
2024-03-11,0.0,31.0,21.0,14.0,58.0,2.0,4.9
2024-03-12,8.0,30.0,20.0,19.0,77.0,2.8,4.5
2024-03-13,0.0,33.5,19.0,23.0,76.0,1.6,4.1
2024-03-14,0.0,32.5,21.5,21.0,85.0,2.4,3.7
2024-03-15,0.0,31.5,20.5,19.0,61.0,1.2,3.3
)__";

// FNV-1a 64 of the CSV of the example. Same value on every compiler, flag set and platform.
constexpr std::uint64_t kExampleCsvHash = 0x5d1e9ca67a5a3cfbULL;

std::uint64_t fnv(std::string_view s) {
  Fnv1a64 h;
  h.text(s);
  return h.value();
}

std::string fixed(double v) {
  // Same notation and precision as the CSV writer (kDecimals, fixed, no locale).
  char buf[512];
  const auto r = std::to_chars(buf, buf + sizeof buf, v, std::chars_format::fixed, kDecimals);
  return std::string(buf, r.ptr);
}

std::vector<std::string> split(const std::string& line, char sep) {
  std::vector<std::string> out;
  std::size_t start = 0;
  while (true) {
    const std::size_t end = line.find(sep, start);
    out.push_back(line.substr(start, end == std::string::npos ? std::string::npos : end - start));
    if (end == std::string::npos) return out;
    start = end + 1;
  }
}

// Data rows of a CSV (header excluded, comment lines excluded), split into fields.
std::vector<std::vector<std::string>> csv_rows(const std::string& csv, std::vector<std::string>* header = nullptr) {
  std::vector<std::vector<std::string>> rows;
  bool first = true;
  for (const std::string& line : split(csv, '\n')) {
    if (line.empty() || line[0] == '#') continue;
    if (first) {
      if (header) *header = split(line, ',');
      first = false;
      continue;
    }
    rows.push_back(split(line, ','));
  }
  return rows;
}

int column(const std::vector<std::string>& header, const std::string& name) {
  for (std::size_t i = 0; i < header.size(); ++i)
    if (header[i] == name) return static_cast<int>(i);
  return -1;
}

Scenario example_scenario() { return parse_scenario(kExampleScenario, "sintetico.cenario"); }
Weather example_weather() { return parse_weather(kExampleWeather, "sintetico_clima.csv"); }

// Scenario text with one key replaced (or removed when value is empty).
std::string with_key(const std::string& text, const std::string& key, const std::string& value) {
  std::string out;
  for (const std::string& line : split(text, '\n')) {
    if (line.rfind(key + " =", 0) == 0) {
      if (!value.empty()) out += key + " = " + value + "\n";
      continue;
    }
    if (!line.empty()) out += line + "\n";
  }
  return out;
}
std::string scenario_with(const std::string& key, const std::string& value) { return with_key(kExampleScenario, key, value); }

// Example scenario bound to another series: weather_sha256, start_date and end_date follow the
// series (whole series), then the extra key/value pairs are applied.
std::string scenario_for(const std::string& weather_text, const std::vector<std::pair<std::string, std::string>>& extra = {}) {
  const Weather w = parse_weather(weather_text, "bind.csv");
  std::string t = with_key(kExampleScenario, "weather_sha256", text_sha256(weather_text));
  t = with_key(t, "start_date", format_date(w.days.front().date));
  t = with_key(t, "end_date", format_date(w.days.back().date));
  for (const auto& kv : extra) t = with_key(t, kv.first, kv.second);
  return t;
}

// CSV without its footer (the lines starting with '#').
std::string csv_body(const std::string& csv) {
  std::string out;
  for (const std::string& line : split(csv, '\n'))
    if (!line.empty() && line[0] != '#') out += line + "\n";
  return out;
}

std::string hex16(std::uint64_t v) {
  std::string hex(16, '0');
  for (int i = 15; i >= 0; --i, v >>= 4) hex[static_cast<std::size_t>(i)] = "0123456789abcdef"[v & 0xF];
  return hex;
}

// Weather of n days from 2023-12-30 with the same values every day.
std::string constant_weather(int n, const std::string& values /* pr,Tmax,Tmin,Rs,RH,u2 */) {
  std::string out = "date,pr,Tmax,Tmin,Rs,RH,u2\n";
  Date d{2023, 12, 30};
  for (int i = 0; i < n; ++i, d = next_day(d)) out += format_date(d) + "," + values + "\n";
  return out;
}

// Runs f and checks that it throws InputError at the given line with the text in the reason.
template <typename F>
void expect_input_error(F f, int line, const std::string& part, const char* file, int at) {
  try {
    f();
    mini_test::fail(file, at, "esperava InputError (" + part + ")");
  } catch (const InputError& e) {
    if (e.line() != line)
      mini_test::fail(file, at, "linha " + std::to_string(e.line()) + " em vez de " + std::to_string(line) + ": " + e.what());
    if (e.reason().find(part) == std::string::npos)
      mini_test::fail(file, at, std::string("motivo sem '") + part + "': " + e.what());
  } catch (const std::exception& e) {
    mini_test::fail(file, at, std::string("exceção de outro tipo: ") + e.what());
  }
}
#define EXPECT_INPUT_ERROR(expr, line, part) expect_input_error([&] { (void)(expr); }, line, part, __FILE__, __LINE__)

}  // namespace

TEST("cenário: hash do CSV do exemplo sintético é o fixado e o rodapé traz format, sha256 das entradas e o hash do ledger") {
  const Scenario s = example_scenario();
  const Weather w = example_weather();
  const Result r = run(s, w);
  const std::string csv = to_csv(s, w, r);
  CHECK_EQ(r.days.size(), std::size_t{30});
  if (fnv(csv) != kExampleCsvHash) {
    char buf[17];
    std::uint64_t v = fnv(csv);
    for (int i = 15; i >= 0; --i, v >>= 4) buf[i] = "0123456789abcdef"[v & 0xF];
    buf[16] = 0;
    mini_test::fail(__FILE__, __LINE__, std::string("hash do CSV ") + buf);
  }
  std::vector<std::string> lines = split(csv, '\n');
  CHECK(lines.back().empty());  // ends with LF
  lines.pop_back();
  // Footer in the order of kCsvFooter; the ledger hash is the last line.
  const std::size_t n = lines.size();
  CHECK(lines[n - 5] == "# format = 1");
  CHECK(lines[n - 4] == "# scenario = sintetico");
  CHECK(lines[n - 3] == "# scenario_sha256 = " + text_sha256(kExampleScenario));
  CHECK(lines[n - 2] == "# weather_sha256 = " + text_sha256(kExampleWeather));
  CHECK(lines[n - 1] == "# ledger_fnv1a64 = " + hex16(r.ledger_hash));
  CHECK(s.sha256 == text_sha256(kExampleScenario));
  CHECK(w.sha256 == s.weather_sha256);
  std::string header;
  for (int i = 0; i < kCsvColumnCount; ++i) header += (i ? "," : "") + std::string(kCsvColumns[i]);
  CHECK(lines.front() == header);
  CHECK(csv.find('\r') == std::string::npos);
}

TEST("cenário: ET0 de cada linha é a da et0_day chamada direto, com ea pela Eq. 19 e G = 0") {
  const Scenario s = example_scenario();
  const Weather w = example_weather();
  const Result r = run(s, w);
  std::vector<std::string> header;
  const auto rows = csv_rows(to_csv(s, w, r), &header);
  CHECK_EQ(rows.size(), w.days.size());
  const int c_et0 = column(header, "et0_mm"), c_ea = column(header, "ea_kpa"), c_epot = column(header, "e_pot_mm");
  const int c_ra = column(header, "ra_mj"), c_rso = column(header, "rso_mj"), c_rn = column(header, "rn_mj");
  const int c_doy = column(header, "doy");
  const fao56::Site site{fao56::deg_to_rad(s.latitude_deg), s.altitude_m};
  for (std::size_t i = 0; i < w.days.size(); ++i) {
    const WeatherDay& d = w.days[i];
    const int doy = day_of_year(d.date);
    const double ea = fao56::ea_from_rh_mean(d.tmax_c, d.tmin_c, d.rh_pct);
    const fao56::Et0Day e = fao56::et0_day(site, fao56::DailyWeather{doy, d.tmax_c, d.tmin_c, ea, d.u2_ms, d.rs_mj, 0.0});
    CHECK(r.days[i].et0.et0 == e.et0);
    CHECK(r.days[i].ea_kpa == ea);
    CHECK(r.days[i].e_pot_mm == s.kc_max * e.et0);
    CHECK(rows[i][static_cast<std::size_t>(c_et0)] == fixed(e.et0));
    CHECK(rows[i][static_cast<std::size_t>(c_ea)] == fixed(ea));
    CHECK(rows[i][static_cast<std::size_t>(c_epot)] == fixed(s.kc_max * e.et0));
    CHECK(rows[i][static_cast<std::size_t>(c_ra)] == fixed(e.sun.ra));
    CHECK(rows[i][static_cast<std::size_t>(c_rso)] == fixed(e.rso));
    CHECK(rows[i][static_cast<std::size_t>(c_rn)] == fixed(e.rn));
    CHECK(rows[i][static_cast<std::size_t>(c_doy)] == std::to_string(doy));
  }
}

TEST("cenário: o ledger fecha todo dia e repete o SingleLayer chamado direto com p = REW/TEW") {
  const Scenario s = example_scenario();
  const Weather w = example_weather();
  const Result r = run(s, w);
  const double tew = (s.theta_fc - s.theta_dry) * s.depth_m * 1000.0;
  CHECK(total_evaporable_water_mm(s) == tew);
  CHECK(evaporation_p(s) == s.rew_mm / tew);
  water::SingleLayer layer({water::CellSoil{s.area_m2, s.depth_m, s.theta_fc, s.theta_wp, s.theta_dry, s.curve_number}},
                           {s.theta_initial});
  CHECK_EQ(r.initial_storage_ml, layer.storage(0));
  std::int64_t previous = r.initial_storage_ml;
  for (std::size_t i = 0; i < r.days.size(); ++i) {
    const auto direct = layer.step_day({w.days[i].pr_mm},
                                       {{water::Claim{water::Sink::kEvaporation, r.days[i].e_pot_mm, s.rew_mm / tew}}});
    const water::CellDay& a = r.days[i].water;
    const water::CellDay& b = direct[0];
    CHECK_EQ(a.storage_start, previous);
    CHECK_EQ(a.storage_end, a.storage_start + a.rain - a.runoff - a.evaporation - a.drainage);
    CHECK_EQ(a.transpiration, std::int64_t{0});
    CHECK_EQ(a.applied, std::int64_t{0});
    CHECK_EQ(a.rain, b.rain);
    CHECK_EQ(a.runoff, b.runoff);
    CHECK_EQ(a.evaporation, b.evaporation);
    CHECK_EQ(a.drainage, b.drainage);
    CHECK_EQ(a.storage_end, b.storage_end);
    CHECK(r.days[i].kr == b.reduction[0]);
    CHECK(r.days[i].theta == static_cast<double>(a.storage_end) / (s.depth_m * s.area_m2 * 1.0e6));
    CHECK(r.days[i].storage_mm == static_cast<double>(a.storage_end) / (s.area_m2 * 1000.0));
    previous = a.storage_end;
  }
  Fnv1a64 h;
  layer.hash_into(h);
  CHECK_EQ(r.ledger_hash, h.value());
}

TEST("cenário: escoamento igual a runoff_curve_number_mm da chuva do dia") {
  const Scenario s = example_scenario();
  const Weather w = example_weather();
  const Result r = run(s, w);
  int days_with_runoff = 0;
  for (const DayRow& d : r.days) {
    const std::int64_t q = to_units(water::mm_to_ml(water::runoff_curve_number_mm(d.weather.pr_mm, s.curve_number), s.area_m2));
    CHECK_EQ(d.water.runoff, q);
    CHECK_EQ(d.water.rain, to_units(water::mm_to_ml(d.weather.pr_mm, s.area_m2)));
    CHECK(d.runoff_mm == static_cast<double>(q) / (s.area_m2 * 1000.0));
    if (q > 0) ++days_with_runoff;
  }
  CHECK(days_with_runoff >= 2);  // the example has rain above Ia on two days
}

TEST("cenário: drenagem só do que passa da capacidade de campo, no mesmo dia") {
  const Scenario s = example_scenario();
  const Weather w = example_weather();
  const Result r = run(s, w);
  const std::int64_t fc = to_units(s.theta_fc * s.depth_m * s.area_m2 * 1.0e6);
  int days_with_drainage = 0;
  for (const DayRow& d : r.days) {
    const water::CellDay& c = d.water;
    CHECK(c.storage_end <= fc);
    const std::int64_t before = c.storage_start + c.rain - c.runoff - c.evaporation;
    if (before > fc) {
      CHECK_EQ(c.drainage, before - fc);
      CHECK_EQ(c.storage_end, fc);
      ++days_with_drainage;
    } else {
      CHECK_EQ(c.drainage, std::int64_t{0});
    }
  }
  CHECK(days_with_drainage >= 2);
}

TEST("cenário: secagem sem chuva com evaporação <= potencial, Kr caindo e parada no seco ao ar") {
  const std::string text = constant_weather(400, "0,32,20,22,60,2");
  const Scenario s = parse_scenario(scenario_for(text, {{"theta_initial", "0.30"}}), "seca.cenario");
  const Weather w = parse_weather(text, "seca.csv");
  const Result r = run(s, w);
  const std::int64_t dry = to_units(s.theta_dry * s.depth_m * s.area_m2 * 1.0e6);
  std::int64_t previous = r.initial_storage_ml;
  double previous_kr = 1.0;
  for (const DayRow& d : r.days) {
    const std::int64_t e_pot_ml = to_units(water::mm_to_ml(d.e_pot_mm, s.area_m2));
    CHECK(d.water.evaporation <= e_pot_ml);
    CHECK(d.water.evaporation >= 0);
    CHECK(d.water.storage_end <= previous);
    CHECK(d.water.storage_end >= dry);
    CHECK(d.kr <= previous_kr);
    CHECK_EQ(d.water.drainage, std::int64_t{0});
    previous = d.water.storage_end;
    previous_kr = d.kr;
  }
  CHECK(r.days.front().kr == 1.0);  // starts at field capacity, De = 0 < REW
  // Fixed point of the integer books: Kr * E_pot rounds to 0 mL, i.e. (W - dry) < 0.5 mL *
  // (TEW - REW) / E_pot, both in mL over the cell.
  const DayRow& last = r.days.back();
  const double e_pot_ml = water::mm_to_ml(last.e_pot_mm, s.area_m2);
  const double span_ml = water::mm_to_ml(total_evaporable_water_mm(s) - s.rew_mm, s.area_m2);
  CHECK(static_cast<double>(last.water.storage_end - dry) < 0.5 * span_ml / e_pot_ml + 1.0);
  CHECK_EQ(last.water.evaporation, std::int64_t{0});
}

TEST("cenário: começando no seco ao ar não há evaporação e a água fica no piso") {
  const std::string text = constant_weather(10, "0,32,20,22,60,2");
  const Scenario s = parse_scenario(scenario_for(text, {{"theta_initial", "0.06"}}), "seco.cenario");
  const Result r = run(s, parse_weather(text, "seco.csv"));
  for (const DayRow& d : r.days) {
    CHECK_EQ(d.water.evaporation, std::int64_t{0});
    CHECK(d.kr == 0.0);
    CHECK_EQ(d.water.storage_end, r.initial_storage_ml);
  }
}

TEST("cenário: sem a coluna ETo a coluna eto_grade_mm sai vazia") {
  const std::string text = constant_weather(3, "0,32,20,22,60,2");
  const Scenario s0 = parse_scenario(scenario_for(text), "sem_eto.cenario");
  const Weather w = parse_weather(text, "sem_eto.csv");
  CHECK(!w.has_eto);
  std::vector<std::string> header;
  const auto rows = csv_rows(to_csv(s0, w, run(s0, w)), &header);
  const int c = column(header, "eto_grade_mm");
  CHECK(c >= 0);
  for (const auto& row : rows) {
    CHECK_EQ(row.size(), static_cast<std::size_t>(kCsvColumnCount));
    CHECK(row[static_cast<std::size_t>(c)].empty());
  }
  const Scenario s = example_scenario();
  const Weather we = example_weather();
  CHECK(we.has_eto);
  const auto rows_e = csv_rows(to_csv(s, we, run(s, we)), &header);
  CHECK(rows_e[0][static_cast<std::size_t>(c)] == fixed(we.days[0].eto_mm));
}

TEST("cenário: BOM e CRLF nos dois arquivos não mudam os sha256 nem o CSV, byte a byte") {
  const Scenario s = example_scenario();
  const Weather w = example_weather();
  const std::string base = to_csv(s, w, run(s, w));
  auto windows = [](const std::string& text) {
    std::string out = "\xEF\xBB\xBF";
    for (const std::string& line : split(text, '\n'))
      if (!line.empty()) out += line + "\r\n";
    return out;
  };
  CHECK(normalized_text(windows(kExampleWeather)) == kExampleWeather);
  CHECK(text_sha256(windows(kExampleWeather)) == text_sha256(kExampleWeather));
  CHECK(normalized_text("a\r\nb\r\rc\r") == "a\nb\r\rc\r");  // only CRLF pairs change
  const Scenario s2 = parse_scenario(windows(kExampleScenario), "crlf.cenario");
  const Weather w2 = parse_weather(windows(kExampleWeather), "crlf.csv");
  CHECK(s2.sha256 == s.sha256);
  CHECK(to_csv(s2, w2, run(s2, w2)) == base);
}

TEST("cenário: colunas em outra ordem, espaços e comentário depois do valor dão as mesmas linhas de dados") {
  const Scenario s = example_scenario();
  const std::string base = csv_body(to_csv(s, example_weather(), run(s, example_weather())));
  std::string reversed;
  for (const std::string& line : split(kExampleWeather, '\n')) {
    if (line.empty() || line[0] == '#') continue;
    const auto f = split(line, ',');
    for (std::size_t i = f.size(); i-- > 0;) reversed += " " + f[i] + (i ? "\t," : "\n");
  }
  std::string commented;
  for (const std::string& line : split(scenario_for(reversed), '\n'))
    if (!line.empty()) commented += line + "   # comment after the value\n";
  const Scenario sr = parse_scenario(commented, "invertida.cenario");
  const Weather wr = parse_weather(reversed, "invertida.csv");
  CHECK(csv_body(to_csv(sr, wr, run(sr, wr))) == base);
}

TEST("cenário: o CSV não depende do locale do processo") {
  const Scenario s = example_scenario();
  const Weather w = example_weather();
  const std::uint64_t before = fnv(to_csv(s, w, run(s, w)));
  const char* const comma_locales[] = {"pt_BR.UTF-8", "pt_BR.utf8", "de_DE.UTF-8", "de_DE.utf8", "Portuguese_Brazil.1252"};
  for (const char* name : comma_locales) {
    if (std::setlocale(LC_ALL, name) == nullptr) continue;
    const Scenario s2 = example_scenario();
    const Weather w2 = example_weather();
    CHECK_EQ(fnv(to_csv(s2, w2, run(s2, w2))), before);
  }
  std::setlocale(LC_ALL, "C");
  CHECK_EQ(before, kExampleCsvHash);
}

TEST("cenário: chave desconhecida, repetida, ausente, vazia ou não numérica é erro com a linha") {
  // Lines of the example: 3 format, 4 name, 5 latitude_deg, ... 19 end_date (kScenarioKeys order).
  const std::string ex = kExampleScenario;
  EXPECT_INPUT_ERROR(parse_scenario(ex + "color = blue\n", "x"), 20, "unknown key 'color'");
  EXPECT_INPUT_ERROR(parse_scenario(ex + "kc_max = 1.0\n", "x"), 20, "repeated (first at line 14)");
  EXPECT_INPUT_ERROR(parse_scenario(scenario_with("curve_number", ""), "x"), 0, "curve_number");
  EXPECT_INPUT_ERROR(parse_scenario(scenario_with("depth_m", "0,25"), "x"), 8, "not a finite number");
  EXPECT_INPUT_ERROR(parse_scenario(scenario_with("depth_m", "nan"), "x"), 8, "not a finite number");
  EXPECT_INPUT_ERROR(parse_scenario(scenario_with("depth_m", "0.25 m"), "x"), 8, "not a finite number");
  EXPECT_INPUT_ERROR(parse_scenario("name =\n", "x"), 1, "empty value");
  EXPECT_INPUT_ERROR(parse_scenario("name sintetico\n", "x"), 1, "key = value");
  EXPECT_INPUT_ERROR(parse_scenario(scenario_with("weather", "/tmp/clima.csv"), "x"), 16, "relative");
  EXPECT_INPUT_ERROR(parse_scenario(scenario_with("weather", "C:\\clima.csv"), "x"), 16, "relative");
  EXPECT_INPUT_ERROR(parse_scenario(scenario_with("theta_initial", "0.31"), "x"), 12, "theta_initial");
  EXPECT_INPUT_ERROR(parse_scenario(scenario_with("curve_number", "0"), "x"), 13, "curve_number");
}

TEST("cenário: rew_mm igual ou maior que TEW é erro na linha do rew_mm") {
  // TEW = (0.30 - 0.06) * 0.25 * 1000 = 60 mm in the example.
  EXPECT_INPUT_ERROR(parse_scenario(scenario_with("rew_mm", "60"), "x"), 15, "TEW");
  EXPECT_INPUT_ERROR(parse_scenario(scenario_with("rew_mm", "75"), "x"), 15, "TEW");
  EXPECT_INPUT_ERROR(parse_scenario(scenario_with("rew_mm", "-1"), "x"), 15, "rew_mm");
  CHECK(parse_scenario(scenario_with("rew_mm", "59.9"), "x").rew_mm == 59.9);
  // The same check guards run() for a scenario built in code.
  Scenario s = example_scenario();
  s.rew_mm = 60.0;
  CHECK_THROWS(run(s, example_weather()));
}

TEST("cenário: série com valor ausente, não numérico, coluna errada ou data com falha é erro com a linha") {
  const std::string head = "date,pr,Tmax,Tmin,Rs,RH,u2\n";
  EXPECT_INPUT_ERROR(parse_weather(head + "2024-01-01,0,30,20,,60,2\n", "w"), 2, "missing value in column 'Rs'");
  EXPECT_INPUT_ERROR(parse_weather(head + "2024-01-01,0,30,20,NA,60,2\n", "w"), 2, "'Rs' is not a finite number");
  EXPECT_INPUT_ERROR(parse_weather(head + "2024-01-01,0,30,20,22,60\n", "w"), 2, "expected 7 fields, found 6");
  EXPECT_INPUT_ERROR(parse_weather(head + "2024-01-01,0,30,20,22,60,2\n2024-01-03,0,30,20,22,60,2\n", "w"), 3,
                     "expected 2024-01-02");
  EXPECT_INPUT_ERROR(parse_weather(head + "2024-01-01,0,30,20,22,60,2\n2024-01-01,0,30,20,22,60,2\n", "w"), 3,
                     "does not follow");
  EXPECT_INPUT_ERROR(parse_weather(head + "2023-02-29,0,30,20,22,60,2\n", "w"), 2, "date");
  EXPECT_INPUT_ERROR(parse_weather(head + "01/01/2024,0,30,20,22,60,2\n", "w"), 2, "date");
  EXPECT_INPUT_ERROR(parse_weather("date,pr,Tmax,Tmin,Rs,RH\n", "w"), 1, "missing column(s): u2");
  EXPECT_INPUT_ERROR(parse_weather("date,pr,Tmax,Tmin,Rs,RH,u2,tmax\n", "w"), 1, "unknown column 'tmax'");
  EXPECT_INPUT_ERROR(parse_weather("date,pr,Tmax,Tmin,Rs,RH,u2,pr\n", "w"), 1, "column 'pr' repeated");
  EXPECT_INPUT_ERROR(parse_weather(head, "w"), 0, "no daily rows");
  EXPECT_INPUT_ERROR(parse_weather("# only a comment\n", "w"), 0, "no header");
  EXPECT_INPUT_ERROR(parse_weather(head + "2024-01-01,-1,30,20,22,60,2\n", "w"), 2, "pr must be >= 0");
  EXPECT_INPUT_ERROR(parse_weather(head + "2024-01-01,0,30,20,22,101,2\n", "w"), 2, "RH");
  EXPECT_INPUT_ERROR(parse_weather(head + "2024-01-01,0,20,30,22,60,2\n", "w"), 2, "Tmax");
}

TEST("cenário: datas, dia do ano e caminho da série") {
  Date d;
  CHECK(parse_date("2024-02-29", d));
  CHECK_EQ(day_of_year(d), 60);
  CHECK(format_date(next_day(d)) == "2024-03-01");
  CHECK(parse_date("2023-12-31", d));
  CHECK_EQ(day_of_year(d), 365);
  CHECK(format_date(next_day(d)) == "2024-01-01");
  CHECK(parse_date("2024-12-31", d));
  CHECK_EQ(day_of_year(d), 366);
  CHECK(!parse_date("1900-02-29", d));
  CHECK(parse_date("2000-02-29", d));
  CHECK(!parse_date("2024-13-01", d));
  CHECK(!parse_date("2024-1-01", d));
  CHECK(!parse_date(" 2024-01-01", d));
  CHECK(resolve_weather_path("cenarios/a.cenario", "clima.csv") == "cenarios/clima.csv");
  CHECK(resolve_weather_path("a.cenario", "clima.csv") == "clima.csv");
  CHECK(resolve_weather_path("c:\\x\\a.cenario", "..\\clima.csv") == "c:\\x\\..\\clima.csv");
  EXPECT_INPUT_ERROR(read_file("/nonexistent/dir/a.cenario"), 0, "cannot open");
}

TEST("cenário: ET0 negativa para o balanço com BalanceError na linha do dia") {
  // Synthetic polar-winter day: little sun, no wind, so Rn < 0 and ET0 < 0. The one-layer
  // balance has no condensation; the run stops instead of inventing a clip.
  const std::string text = "date,pr,Tmax,Tmin,Rs,RH,u2\n2024-06-20,0,20,10,4,50,2\n2024-06-21,0,20,10,2,50,0\n";
  const Scenario s = parse_scenario(scenario_for(text, {{"latitude_deg", "-60"}}), "polar.cenario");
  const Weather w = parse_weather(text, "w");
  try {
    (void)run(s, w);
    mini_test::fail(__FILE__, __LINE__, "esperava BalanceError");
  } catch (const BalanceError& e) {
    CHECK_EQ(e.line(), 3);
    CHECK(e.reason().find("2024-06-21") != std::string::npos);
    CHECK(e.reason().find("negative") != std::string::npos);
  }
}

TEST("cenário: SHA-256 do núcleo bate com os vetores do FIPS 180-2 e com bordas de bloco") {
  // Expected digests computed with Python hashlib.sha256 on the same bytes.
  CHECK(sha256_hex("") == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855");
  CHECK(sha256_hex("abc") == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad");
  CHECK(sha256_hex("abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq") ==
        "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1");
  CHECK(sha256_hex(std::string(1000000, 'a')) == "cdc76e5c9914fb9281a1c7e284d73e67f1809a48a497200e046d39ccc7112cd0");
  CHECK(sha256_hex(std::string(55, 'x')) == "d5e285683cd4efc02d021a5c62014694958901005d6f71e89e0989fac77e4072");
  CHECK(sha256_hex(std::string(56, 'x')) == "04c26261370ee7541549d16dee320c723e3fd14671e66a099afe0a377c16888e");
  CHECK(sha256_hex(std::string(64, 'x')) == "7ce100971f64e7001e8fe5a51973ecdfe1ced42befe7ee8d5fd6219506b5393c");
  CHECK(sha256_hex(std::string(119, 'x')) == "000b48d4edf0fa7bee3c6236ecd2785baa5db4eeb8bb54341b029e0d9fa5fb0c");
  // Data files of the example (hashlib.sha256 of tests/data/sintetico_clima.csv and .cenario).
  CHECK(text_sha256(kExampleWeather) == "fbe519e7de47d77003d6badb1b2ba14516d08ebba34895f4cb5e2f25d3d6b030");
  CHECK(text_sha256(kExampleScenario) == "d3cc51186b7465d2f015280b602839891fb90d0f88eed21047207cdf7b849e7a");
}

TEST("cenário: format ausente, outro número ou não inteiro é erro, e vem antes da chave desconhecida") {
  EXPECT_INPUT_ERROR(parse_scenario(scenario_with("format", ""), "x"), 0, "missing key(s): format");
  EXPECT_INPUT_ERROR(parse_scenario(scenario_with("format", "2"), "x"), 3, "format 2 is not supported");
  EXPECT_INPUT_ERROR(parse_scenario(scenario_with("format", "0"), "x"), 3, "not supported");
  EXPECT_INPUT_ERROR(parse_scenario(scenario_with("format", "1.0"), "x"), 3, "integer 1");
  EXPECT_INPUT_ERROR(parse_scenario(scenario_with("format", "01x"), "x"), 3, "integer 1");
  // A file of a later format with a key this build does not know is reported by its format.
  EXPECT_INPUT_ERROR(parse_scenario("new_key = 3\n" + scenario_with("format", "2"), "x"), 4, "format 2");
  CHECK_EQ(example_scenario().format, kFormat);
  Scenario s = example_scenario();
  s.format = 2;
  CHECK_THROWS(run(s, example_weather()));
}

TEST("cenário: name só com [a-z0-9][a-z0-9.-]* e até 64 caracteres") {
  const char* const bad[] = {"Sintetico", "com espaco", ".a", "-a", "a_b", "a/b", "cen\xC3\xA1rio", "a\rb"};
  for (const char* v : bad) EXPECT_INPUT_ERROR(parse_scenario(scenario_with("name", v), "x"), 4, "name");
  EXPECT_INPUT_ERROR(parse_scenario(scenario_with("name", std::string(65, 'a')), "x"), 4, "longer than 64");
  CHECK(parse_scenario(scenario_with("name", std::string(64, 'a')), "x").name.size() == 64);
  CHECK(parse_scenario(scenario_with("name", "pesqueira.r1-2010"), "x").name == "pesqueira.r1-2010");
  CHECK(parse_scenario(scenario_with("name", "0"), "x").name == "0");
}

TEST("cenário: weather_sha256 malformado é erro na linha; série diferente é erro no run") {
  const std::string upper = "FBE519E7DE47D77003D6BADB1B2BA14516D08EBBA34895F4CB5E2F25D3D6B030";
  EXPECT_INPUT_ERROR(parse_scenario(scenario_with("weather_sha256", upper), "x"), 17, "lowercase hex");
  EXPECT_INPUT_ERROR(parse_scenario(scenario_with("weather_sha256", std::string(63, 'a')), "x"), 17, "64");
  EXPECT_INPUT_ERROR(parse_scenario(scenario_with("weather_sha256", std::string(64, 'g')), "x"), 17, "hex");
  // One byte changed in the series (a comment) changes the sha256: the run refuses it.
  const Scenario s = example_scenario();
  const Weather other = parse_weather(std::string(kExampleWeather) + "# one more line\n", "outra.csv");
  CHECK(other.sha256 != s.weather_sha256);
  EXPECT_INPUT_ERROR(run(s, other), 17, "does not match the series outra.csv");
}

TEST("cenário: start_date e end_date válidos, na série e em ordem; o run cobre só o intervalo") {
  EXPECT_INPUT_ERROR(parse_scenario(scenario_with("start_date", "2024-02-30"), "x"), 18, "valid YYYY-MM-DD");
  EXPECT_INPUT_ERROR(parse_scenario(scenario_with("end_date", "15/03/2024"), "x"), 19, "valid YYYY-MM-DD");
  EXPECT_INPUT_ERROR(parse_scenario(scenario_with("end_date", "2024-02-14"), "x"), 19, "before start_date");
  const Weather w = example_weather();
  EXPECT_INPUT_ERROR(run(parse_scenario(scenario_with("start_date", "2024-02-14"), "x"), w), 18,
                     "start_date 2024-02-14 is not in the series");
  EXPECT_INPUT_ERROR(run(parse_scenario(scenario_with("end_date", "2024-03-16"), "x"), w), 19,
                     "end_date 2024-03-16 is not in the series");
  // One day: start == end.
  const Result one = run(parse_scenario(with_key(scenario_with("start_date", "2024-02-29"), "end_date", "2024-02-29"), "x"), w);
  CHECK_EQ(one.days.size(), std::size_t{1});
  CHECK(format_date(one.days[0].weather.date) == "2024-02-29");
  CHECK_EQ(one.days[0].doy, 60);
}

TEST("cenário: intervalo dentro da série dá as mesmas linhas que a série cortada, com theta_initial em start_date") {
  const std::string sub = with_key(with_key(scenario_with("start_date", "2024-02-20"), "end_date", "2024-03-05"),
                                   "theta_initial", "0.21");
  const Scenario s = parse_scenario(sub, "sub.cenario");
  const Weather w = example_weather();
  const Result r = run(s, w);
  CHECK_EQ(r.days.size(), std::size_t{15});
  CHECK(format_date(r.days.front().weather.date) == "2024-02-20");
  CHECK(format_date(r.days.back().weather.date) == "2024-03-05");
  CHECK_EQ(r.days.front().water.storage_start, to_units(0.21 * s.depth_m * s.area_m2 * 1.0e6));
  // The same days in a series file of their own.
  std::string cut;
  for (const std::string& line : split(kExampleWeather, '\n')) {
    if (line.empty()) continue;
    if (line[0] == '#' || line.rfind("date", 0) == 0 || (line.substr(0, 10) >= "2024-02-20" && line.substr(0, 10) <= "2024-03-05"))
      cut += line + "\n";
  }
  const Scenario sc = parse_scenario(scenario_for(cut, {{"theta_initial", "0.21"}}), "cut.cenario");
  const Weather wc = parse_weather(cut, "cut.csv");
  const Result rc = run(sc, wc);
  CHECK(csv_body(to_csv(sc, wc, rc)) == csv_body(to_csv(s, w, r)));
  CHECK_EQ(rc.ledger_hash, r.ledger_hash);
}

TEST("cenário: run_text confere o weather_sha256 antes de ler a série, então arquivo errado dá erro de hash e não de sintaxe") {
  // Same text and same result as run_file on tests/data.
  CHECK_EQ(fnv(run_text(kExampleScenario, "sintetico.cenario", kExampleWeather, "sintetico_clima.csv")), kExampleCsvHash);
  // Another file with bad syntax (wrong header) under the same name: the hash is reported.
  const std::string wrong = "this is not, a weather series\n2024-02-15,x\n";
  EXPECT_INPUT_ERROR(run_text(kExampleScenario, "sintetico.cenario", wrong, "sintetico_clima.csv"), 17,
                     "weather_sha256 does not match the series sintetico_clima.csv");
  // Control: with the hash of that file the syntax error itself is reported, in the series.
  try {
    (void)run_text(scenario_for(kExampleWeather, {{"weather_sha256", text_sha256(wrong)}}), "s", wrong, "w.csv");
    mini_test::fail(__FILE__, __LINE__, "esperava InputError da série");
  } catch (const InputError& e) {
    CHECK(e.source() == "w.csv");
    CHECK(e.reason().find("unknown column") != std::string::npos);
  }
}

TEST("cenário: to_csv recusa scenario_sha256 ou weather_sha256 vazio com erro interno (código 4 no executável)") {
  const Scenario s = example_scenario();
  const Weather w = example_weather();
  const Result r = run(s, w);
  Scenario no_hash = s;
  no_hash.sha256.clear();
  Weather w_no_hash = w;
  w_no_hash.sha256.clear();
  auto internal = [&](const Scenario& sc, const Weather& we) {
    try {
      (void)to_csv(sc, we, r);
      return false;
    } catch (const InputError&) {
      return false;  // must not look like an input error (code 2)
    } catch (const BalanceError&) {
      return false;
    } catch (const std::logic_error&) {
      return true;
    }
  };
  CHECK(internal(no_hash, w));
  CHECK(internal(s, w_no_hash));
  CHECK(to_csv(s, w, r).find("# scenario_sha256 = " + s.sha256 + "\n") != std::string::npos);
}
