// test_scenario_hostil.cpp — hostile inputs for the scenario file and the weather series
// (QA-4), invariants of the scenario run (QA-1) and the two policy choices of the dev
// (Tmax < Tmin is an input error; negative ET0 stops the run with BalanceError).
//
// Written by QA, without changing the tested code. A failing case here goes back to the dev.
// Every number is a synthetic test value. Cases named "limite" document known behaviour that
// is accepted today and does not block the step (kept apart from the failing cases).
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <functional>
#include <string>
#include <string_view>
#include <vector>

#include "agro/fao56.hpp"
#include "agro/scenario.hpp"
#include "mini_test.hpp"

using namespace agro;
using namespace agro::scenario;

namespace {

const char* const kHeader = "date,pr,Tmax,Tmin,Rs,RH,u2\n";
const char* const kDay1 = "2024-01-01,0,30,20,22,60,2\n";
const char* const kDay2 = "2024-01-02,5,30,20,22,60,2\n";

using Over = std::vector<std::pair<std::string, std::string>>;

const char* const kBaseWeatherText = "date,pr,Tmax,Tmin,Rs,RH,u2\n2024-01-01,0,30,20,22,60,2\n2024-01-02,5,30,20,22,60,2\n";

// Values of a valid scenario, one pair per key of kScenarioKeys (checked by a test below). The
// weather_sha256 is the one of kBaseWeatherText, start and end are its first and last day.
Over base_values() {
  return {{"format", "1"},        {"name", "hostil"},      {"latitude_deg", "-10"},
          {"altitude_m", "400"},  {"area_m2", "1"},        {"depth_m", "0.25"},
          {"theta_fc", "0.30"},   {"theta_wp", "0.15"},    {"theta_dry", "0.06"},
          {"theta_initial", "0.27"}, {"curve_number", "80"}, {"kc_max", "1.2"},
          {"rew_mm", "9"},        {"weather", "clima.csv"}, {"weather_sha256", text_sha256(kBaseWeatherText)},
          {"start_date", "2024-01-01"}, {"end_date", "2024-01-02"}};
}

// Line (1-based) of a key in the text written by build(): the position in kScenarioKeys.
int L(const char* key) {
  for (int i = 0; i < kScenarioKeyCount; ++i)
    if (std::string(kScenarioKeys[i]) == key) return i + 1;
  mini_test::fail(__FILE__, __LINE__, std::string("chave fora de kScenarioKeys: ") + key);
  return 0;
}

// Scenario text with one "key = value" line per key of kScenarioKeys, in that order, so a format
// with more keys never leaves a hole. A key without a value in base_values() is a test failure.
std::string build(const Over& over, const char* eol = "\n") {
  const Over base = base_values();
  std::string s;
  for (int i = 0; i < kScenarioKeyCount; ++i) {
    const std::string key = kScenarioKeys[i];
    const std::string* value = nullptr;
    for (const auto& kv : base)
      if (kv.first == key) value = &kv.second;
    for (const auto& kv : over)
      if (kv.first == key) value = &kv.second;
    if (value == nullptr) {
      mini_test::fail(__FILE__, __LINE__, "sem valor de teste para a chave " + key);
      continue;
    }
    s += key + " = " + *value + eol;
  }
  return s;
}
std::string scenario_with(const std::string& key, const std::string& value, const char* eol = "\n") {
  return build({{key, value}}, eol);
}
std::string valid_scenario() { return build({}); }

// The line of key removed.
std::string without(const std::string& text, const std::string& key) {
  std::string out, line;
  for (std::size_t i = 0; i <= text.size(); ++i) {
    if (i == text.size() || text[i] == '\n') {
      if (line.rfind(key + " =", 0) != 0 && !line.empty()) out += line + "\n";
      line.clear();
    } else {
      line += text[i];
    }
  }
  return out;
}

// Runs fn and checks that it throws InputError at the given line (-1: any line) whose reason
// contains part.
void expect_input(const char* file, int at, const std::function<void()>& fn, int line, const char* part) {
  try {
    fn();
    mini_test::fail(file, at, std::string("esperava InputError com '") + part + "'");
  } catch (const InputError& e) {
    if (line >= 0 && e.line() != line)
      mini_test::fail(file, at, "linha " + std::to_string(e.line()) + " em vez de " + std::to_string(line) + " (" + e.what() + ")");
    if (e.reason().find(part) == std::string::npos)
      mini_test::fail(file, at, std::string("motivo sem '") + part + "': " + e.what());
  } catch (const std::exception& e) {
    mini_test::fail(file, at, std::string("outra exceção: ") + e.what());
  }
}
#define BAD_SCENARIO(text, line, part) \
  expect_input(__FILE__, __LINE__, [&] { (void)parse_scenario((text), "s.cenario"); }, (line), (part))
#define BAD_WEATHER(text, line, part) \
  expect_input(__FILE__, __LINE__, [&] { (void)parse_weather((text), "w.csv"); }, (line), (part))

std::string replace_all(std::string s, const std::string& from, const std::string& to) {
  for (std::size_t p = 0; (p = s.find(from, p)) != std::string::npos; p += to.size()) s.replace(p, from.size(), to);
  return s;
}

// Scenario bound to a series: weather_sha256, start_date and end_date follow the whole series;
// the pairs of over take precedence.
std::string scenario_for(const std::string& weather_text, const Over& over = {}) {
  const Weather w = parse_weather(weather_text, "bind.csv");
  Over all = {{"weather_sha256", w.sha256},
              {"start_date", format_date(w.days.front().date)},
              {"end_date", format_date(w.days.back().date)}};
  all.insert(all.end(), over.begin(), over.end());
  return build(all);
}

std::string csv_text(const std::string& scenario_text, const std::string& weather_text) {
  const Scenario s = parse_scenario(scenario_text, "s.cenario");
  const Weather w = parse_weather(weather_text, "w.csv");
  return to_csv(s, w, run(s, w));
}
std::string csv_of(const std::string& weather_text, const Over& over = {}) {
  return csv_text(scenario_for(weather_text, over), weather_text);
}
// The CSV without its "# ..." footer lines.
std::string body(const std::string& csv) {
  std::string out, line;
  for (char c : csv) {
    if (c == '\n') {
      if (line.empty() || line[0] != '#') out += line + "\n";
      line.clear();
    } else {
      line += c;
    }
  }
  return out;
}
std::vector<std::string> lines_of(const std::string& text) {
  std::vector<std::string> v;
  std::string line;
  for (char c : text) {
    if (c == '\n') {
      v.push_back(line);
      line.clear();
    } else {
      line += c;
    }
  }
  if (!line.empty()) v.push_back(line);
  return v;
}

std::string weather_of(int days) {
  std::string t = kHeader;
  Date d{2024, 2, 20};
  for (int i = 0; i < days; ++i) {
    t += format_date(d) + "," + (i % 7 == 3 ? "12.5" : "0") + ",31,21,20,65,2\n";
    d = next_day(d);
  }
  return t;
}

}  // namespace

// ------------------------------------------------------------------ scenario file, syntax
TEST("hostil cenário: vazio, só espaço, só comentário e só linhas em branco faltam todas as chaves") {
  BAD_SCENARIO("", 0, "missing key(s): format, name");
  BAD_SCENARIO("   \t \n  \n", 0, "missing key(s)");
  BAD_SCENARIO("# nada\n# aqui\n", 0, "missing key(s)");
  BAD_SCENARIO("\n\n\n", 0, "missing key(s)");
  BAD_SCENARIO(std::string("\xEF\xBB\xBF"), 0, "missing key(s)");  // BOM alone
  CHECK(parse_scenario(valid_scenario(), "s").name == "hostil");   // control: the base text is valid
}

TEST("hostil cenário: chave repetida aponta a segunda linha e a primeira, mesmo com valor igual") {
  BAD_SCENARIO(valid_scenario() + "kc_max = 1.2\n", kScenarioKeyCount + 1,
               ("repeated (first at line " + std::to_string(L("kc_max")) + ")").c_str());
  BAD_SCENARIO(valid_scenario() + "name = outro\n", kScenarioKeyCount + 1,
               ("repeated (first at line " + std::to_string(L("name")) + ")").c_str());
  BAD_SCENARIO(valid_scenario() + "weather = clima.csv\n", kScenarioKeyCount + 1, "repeated");
}

TEST("hostil cenário: chave em outra caixa ou com espaço dentro é desconhecida") {
  BAD_SCENARIO(valid_scenario() + "Name = x\n", kScenarioKeyCount + 1, "unknown key 'Name'");
  BAD_SCENARIO(valid_scenario() + "KC_MAX = 1\n", kScenarioKeyCount + 1, "unknown key 'KC_MAX'");
  BAD_SCENARIO(valid_scenario() + "kc max = 1\n", kScenarioKeyCount + 1, "unknown key 'kc max'");
  // The lower-case version of a key that is missing in upper case: missing, not silently accepted.
  std::string t = valid_scenario();
  t.replace(t.find("kc_max"), 6, "Kc_max");
  BAD_SCENARIO(t, L("kc_max"), "unknown key 'Kc_max'");
}

TEST("hostil cenário: linha sem '=', chave vazia, valor vazio e só o sinal") {
  BAD_SCENARIO(valid_scenario() + "kc_max\n", kScenarioKeyCount + 1, "key = value");
  BAD_SCENARIO(valid_scenario() + "= 1\n", kScenarioKeyCount + 1, "key = value");
  BAD_SCENARIO(valid_scenario() + "   =   \n", kScenarioKeyCount + 1, "key = value");
  BAD_SCENARIO(scenario_with("kc_max", ""), L("kc_max"), "empty value");
  BAD_SCENARIO(scenario_with("kc_max", "   \t"), L("kc_max"), "empty value");
  BAD_SCENARIO(scenario_with("name", ""), L("name"), "empty value");
  BAD_SCENARIO(scenario_with("kc_max", "# 1.2"), L("kc_max"), "empty value");  // value swallowed by the comment
}

TEST("hostil cenário: valor numérico com lixo, NaN, inf, vírgula, expoente grande e sinal inválido") {
  const char* bad[] = {"1.2abc", "1.2 abc", "1.2.3", "1,2", "1.2,", "nan", "NaN", "-nan", "inf", "-inf",
                       "infinity", "INF", "1e999", "-1e999", "0x10", "1.2e", "--1", "+1.2", "1_0", "١٫٢", "e5", "."};
  for (const char* v : bad) {
    try {
      (void)parse_scenario(scenario_with("kc_max", v), "s");
      mini_test::fail(__FILE__, __LINE__, std::string("kc_max aceitou '") + v + "'");
    } catch (const InputError& e) {
      if (e.line() != L("kc_max")) mini_test::fail(__FILE__, __LINE__, std::string("linha errada para '") + v + "': " + e.what());
    }
  }
  // Control: forms that must be accepted.
  CHECK(parse_scenario(scenario_with("kc_max", "1.2e0"), "s").kc_max == 1.2);
  CHECK(parse_scenario(scenario_with("kc_max", "12e-1"), "s").kc_max == 1.2);
  CHECK(parse_scenario(scenario_with("kc_max", ".5"), "s").kc_max == 0.5);
  CHECK(parse_scenario(scenario_with("kc_max", "0"), "s").kc_max == 0.0);
  CHECK(parse_scenario(scenario_with("kc_max", "  1.2\t"), "s").kc_max == 1.2);
}

TEST("hostil cenário: BOM, CRLF, sem fim de linha no final e comentário depois do valor dão o mesmo resultado") {
  const std::string lf = valid_scenario();
  const Scenario ref = parse_scenario(lf, "s");
  const std::string variants[] = {
      std::string("\xEF\xBB\xBF") + lf,
      scenario_with("", "", "\r\n"),
      lf.substr(0, lf.size() - 1),                                    // no final newline
      replace_all(lf, "\n", " # comentário\n"),                       // comment after every value
      replace_all(lf, " = ", "=\t"),                                  // tab after '='
      "# cabeçalho\r\n\r\n" + scenario_with("", "", "\r\n"),           // CRLF with comment and blank lines
      std::string("\xEF\xBB\xBF") + scenario_with("", "", "\r\n").substr(0, scenario_with("", "", "\r\n").size() - 2)};
  for (const std::string& t : variants) {
    const Scenario s = parse_scenario(t, "s");
    CHECK(s.name == ref.name && s.weather == ref.weather);
    CHECK(s.latitude_deg == ref.latitude_deg && s.depth_m == ref.depth_m && s.rew_mm == ref.rew_mm &&
          s.curve_number == ref.curve_number && s.kc_max == ref.kc_max);
  }
  // CR in the middle of a line is not a line end: the value is not a number.
  BAD_SCENARIO(scenario_with("kc_max", "1.\r2"), L("kc_max"), "not a finite number");
  // A BOM in the middle of the text is not skipped.
  BAD_SCENARIO(valid_scenario() + "\xEF\xBB\xBF" + "kc_max = 1\n", kScenarioKeyCount + 1, "unknown key");
}

TEST("hostil cenário: byte nulo no valor e no nome da chave") {
  BAD_SCENARIO(scenario_with("kc_max", std::string("1.2\0", 4)), L("kc_max"), "not a finite number");
  BAD_SCENARIO(valid_scenario() + std::string("kc\0max = 1\n", 11), kScenarioKeyCount + 1, "unknown key");
}

// ------------------------------------------------------------------- scenario file, ranges
TEST("hostil cenário: theta fora de ordem, iguais e fora de [0, 1]") {
  BAD_SCENARIO(scenario_with("theta_wp", "0.30"), L("theta_fc"), "theta_wp < theta_fc");     // wp == fc: reported at the theta_fc line
  BAD_SCENARIO(scenario_with("theta_wp", "0.35"), L("theta_fc"), "theta_wp < theta_fc");     // wp > fc
  BAD_SCENARIO(scenario_with("theta_dry", "0.16"), L("theta_wp"), "theta_dry <= theta_wp");  // dry > wp
  BAD_SCENARIO(scenario_with("theta_dry", "-0.01"), L("theta_dry"), "theta_dry must be >= 0");
  BAD_SCENARIO(scenario_with("theta_fc", "1.01"), L("theta_fc"), "theta_fc must be <= 1");
  BAD_SCENARIO(scenario_with("theta_initial", "0.05"), L("theta_initial"), "theta_initial");       // below dry
  BAD_SCENARIO(scenario_with("theta_initial", "0.31"), L("theta_initial"), "theta_initial");       // above fc
  BAD_SCENARIO(scenario_with("theta_initial", "-0.1"), L("theta_initial"), "theta_initial");
  // Control on the edges that are valid.
  CHECK(parse_scenario(scenario_with("theta_dry", "0.15"), "s").theta_dry == 0.15);        // dry == wp
  CHECK(parse_scenario(scenario_with("theta_initial", "0.06"), "s").theta_initial == 0.06);  // == dry
  CHECK(parse_scenario(scenario_with("theta_initial", "0.30"), "s").theta_initial == 0.30);  // == fc
  CHECK(parse_scenario(scenario_with("theta_fc", "1"), "s").theta_fc == 1.0);
}

TEST("hostil cenário: rew_mm igual ao TEW calculado pela própria função é erro, logo abaixo passa") {
  const Scenario base = parse_scenario(valid_scenario(), "s");
  const double tew = total_evaporable_water_mm(base);
  char buf[64];
  std::snprintf(buf, sizeof buf, "%.17g", tew);  // exact round trip of the double
  BAD_SCENARIO(scenario_with("rew_mm", buf), L("rew_mm"), "TEW");
  std::snprintf(buf, sizeof buf, "%.17g", std::nextafter(tew, 0.0));
  CHECK(parse_scenario(scenario_with("rew_mm", buf), "s").rew_mm < tew);
  BAD_SCENARIO(scenario_with("rew_mm", "-0.001"), L("rew_mm"), "rew_mm must be >= 0");
  CHECK(parse_scenario(scenario_with("rew_mm", "0"), "s").rew_mm == 0.0);
  CHECK(evaporation_p(parse_scenario(scenario_with("rew_mm", "0"), "s")) == 0.0);
}

TEST("hostil cenário: curve_number fora de (0, 100]") {
  BAD_SCENARIO(scenario_with("curve_number", "0"), L("curve_number"), "curve_number outside (0, 100]");
  BAD_SCENARIO(scenario_with("curve_number", "-5"), L("curve_number"), "curve_number outside");
  BAD_SCENARIO(scenario_with("curve_number", "100.0001"), L("curve_number"), "curve_number outside");
  BAD_SCENARIO(scenario_with("curve_number", "101"), L("curve_number"), "curve_number outside");
  CHECK(parse_scenario(scenario_with("curve_number", "100"), "s").curve_number == 100.0);
  CHECK(parse_scenario(scenario_with("curve_number", "0.0001"), "s").curve_number == 0.0001);
}

TEST("hostil cenário: latitude, área, profundidade e kc_max nas bordas") {
  BAD_SCENARIO(scenario_with("latitude_deg", "90.0001"), L("latitude_deg"), "latitude_deg outside");
  BAD_SCENARIO(scenario_with("latitude_deg", "-91"), L("latitude_deg"), "latitude_deg outside");
  CHECK(parse_scenario(scenario_with("latitude_deg", "90"), "s").latitude_deg == 90.0);
  CHECK(parse_scenario(scenario_with("latitude_deg", "-90"), "s").latitude_deg == -90.0);
  BAD_SCENARIO(scenario_with("area_m2", "0"), L("area_m2"), "area_m2 must be positive");
  BAD_SCENARIO(scenario_with("area_m2", "-1"), L("area_m2"), "area_m2 must be positive");
  BAD_SCENARIO(scenario_with("depth_m", "0"), L("depth_m"), "depth_m must be positive");
  BAD_SCENARIO(scenario_with("depth_m", "-0.25"), L("depth_m"), "depth_m must be positive");
  BAD_SCENARIO(scenario_with("kc_max", "-0.1"), L("kc_max"), "kc_max must be >= 0");
}

TEST("hostil cenário: weather absoluto é erro e '#' no valor corta o valor") {
  BAD_SCENARIO(scenario_with("weather", "/etc/passwd"), L("weather"), "relative");
  BAD_SCENARIO(scenario_with("weather", "\\\\servidor\\x.csv"), L("weather"), "relative");
  BAD_SCENARIO(scenario_with("weather", "C:\\x.csv"), L("weather"), "relative");
  BAD_SCENARIO(scenario_with("weather", "c:x.csv"), L("weather"), "relative");
  // '#' ends the value: a name with '#' is cut there (DEV choice f), and what is left must be a name.
  CHECK(parse_scenario(scenario_with("name", "a#b"), "s").name == "a");
  BAD_SCENARIO(scenario_with("name", "#b"), L("name"), "empty value");
}

TEST("limite cenário: weather com '..' passa sem erro (QA-4, limite conhecido)") {
  // Not a defect for the V2 scope (the path is relative to the scenario folder, the files are the
  // user's own and the series must match weather_sha256). Revisit if scenarios ever come from
  // outside the machine (mod packs).
  CHECK(parse_scenario(scenario_with("weather", "../outro/clima.csv"), "s").weather == "../outro/clima.csv");
}

// --------------------------------------------------------------------- weather, structure
TEST("hostil série: vazia, só espaço, só comentário, só cabeçalho") {
  BAD_WEATHER("", 0, "no header");
  BAD_WEATHER("   \n\t\n", 0, "no header");
  BAD_WEATHER("\n\n", 0, "no header");
  BAD_WEATHER("# c\n", 0, "no header");
  BAD_WEATHER(std::string("\xEF\xBB\xBF"), 0, "no header");
  BAD_WEATHER(kHeader, 0, "no daily rows");
  BAD_WEATHER(std::string(kHeader) + "# só comentário\n\n", 0, "no daily rows");
  BAD_WEATHER(std::string("\xEF\xBB\xBF") + kHeader, 0, "no daily rows");
}

TEST("hostil série: coluna faltando, repetida, desconhecida e em outra caixa") {
  BAD_WEATHER("date,pr,Tmax,Tmin,Rs,RH\n", 1, "missing column(s): u2");
  BAD_WEATHER("pr,Tmax,Tmin,Rs,RH,u2\n", 1, "missing column(s): date");
  BAD_WEATHER("u2\n", 1, "missing column(s): date, pr, Tmax, Tmin, Rs, RH");
  BAD_WEATHER("date,pr,Tmax,Tmin,Rs,RH,u2,u2\n", 1, "column 'u2' repeated");
  BAD_WEATHER("date,date,pr,Tmax,Tmin,Rs,RH,u2\n", 1, "column 'date' repeated");
  BAD_WEATHER("date,pr,Tmax,Tmin,Rs,RH,u2,ETo,ETo\n", 1, "column 'ETo' repeated");
  BAD_WEATHER("date,pr,Tmax,Tmin,Rs,RH,u2,vento\n", 1, "unknown column 'vento'");
  BAD_WEATHER("Date,pr,Tmax,Tmin,Rs,RH,u2\n", 1, "unknown column 'Date'");
  BAD_WEATHER("date,PR,Tmax,Tmin,Rs,RH,u2\n", 1, "unknown column 'PR'");
  BAD_WEATHER("date,pr,TMAX,Tmin,Rs,RH,u2\n", 1, "unknown column 'TMAX'");
  BAD_WEATHER("date,pr,Tmax,Tmin,Rs,RH,u2,eto\n", 1, "unknown column 'eto'");
  BAD_WEATHER("date,pr,Tmax,Tmin,Rs,RH,u2,\n", 1, "unknown column ''");  // trailing comma in the header
  BAD_WEATHER("date;pr;Tmax;Tmin;Rs;RH;u2\n", 1, "unknown column");       // semicolon separated
  BAD_WEATHER(std::string("# c\n\n") + "date,pr,Tmax,Tmin,Rs,RH,u2,u2\n", 3, "repeated");  // line counts comments
}

TEST("hostil série: linha com campos a mais, a menos, vírgula decimal e vírgula final") {
  BAD_WEATHER(std::string(kHeader) + "2024-01-01,0,30,20,22,60,2,9\n", 2, "expected 7 fields, found 8");
  BAD_WEATHER(std::string(kHeader) + "2024-01-01,0,30,20,22,60\n", 2, "expected 7 fields, found 6");
  BAD_WEATHER(std::string(kHeader) + "2024-01-01\n", 2, "expected 7 fields, found 1");
  BAD_WEATHER(std::string(kHeader) + "2024-01-01,0,30,20,22,60,2,\n", 2, "expected 7 fields, found 8");
  BAD_WEATHER(std::string(kHeader) + "2024-01-01,0,30,20,22,60,2\n2024-01-02,0,30,20,22,60\n", 3, "found 6");
  // A decimal comma is a field separator, never a decimal mark: the row has one field too many.
  BAD_WEATHER(std::string(kHeader) + "2024-01-01,0,30,20,22,60,2,5\n", 2, "found 8");
  BAD_WEATHER(std::string(kHeader) + "2024-01-01,0,30,20,22,60,2\n2024-01-02,0,30,20,22,60,2,5\n", 3, "found 8");
  BAD_WEATHER(std::string(kHeader) + "2024-01-01,0,30,20,22,60,2\n2024-01-02,0,30,20,22,60,2\n,\n", 4, "found 2");
  BAD_WEATHER(std::string(kHeader) + "2024-01-01,0,30,20,22,60,2\n2024-01-02,0,30,20,22,60,2\n2024-01-04,0,30,20,22,60,2\n", 4,
              "expected 2024-01-03");
}

TEST("hostil série: BOM e CRLF dão o mesmo hash e o mesmo CSV inteiro; o resto dá as mesmas linhas") {
  const std::string lf = std::string(kHeader) + kDay1 + kDay2;
  const std::string scenario = scenario_for(lf);
  const std::string ref = csv_text(scenario, lf);
  // Normalised by weather_sha256 (BOM removed, CRLF turned into LF): the scenario of the LF text
  // accepts these texts and the whole CSV, footer included, is the same.
  const std::string same_hash[] = {std::string("\xEF\xBB\xBF") + lf, replace_all(lf, "\n", "\r\n"),
                                   std::string("\xEF\xBB\xBF") + replace_all(lf, "\n", "\r\n")};
  for (const std::string& v : same_hash) CHECK(csv_text(scenario, v) == ref);
  // Other spellings of the same numbers are other texts: each has its own scenario, and the daily
  // rows are the same.
  const std::string others[] = {lf.substr(0, lf.size() - 1),
                                replace_all(lf, "\n", "\r\n").substr(0, replace_all(lf, "\n", "\r\n").size() - 2),
                                replace_all(lf, ",", " , "),
                                replace_all(lf, ",", ",\t"),
                                "# c\n\n" + lf + "\n\n",
                                std::string(kHeader) + "# no meio\n" + kDay1 + "\n" + kDay2,
                                replace_all(lf, ",30,20,22,60,2", ",3.0e1,20.000,22,6e1,2.0")};
  for (const std::string& v : others) CHECK(body(csv_of(v)) == body(ref));
  // A lone CR is not a line break (old Mac): the whole text is one line, and it fails loudly.
  BAD_WEATHER(replace_all(lf, "\n", "\r"), 1, "unknown column");
}

TEST("hostil série: datas inválidas, fora de ordem, repetidas, com buraco e em outro formato") {
  const std::string h = kHeader;
  const char* bad_dates[] = {"2023-02-29", "2024-02-30", "2100-02-29", "2024-13-01", "2024-00-10", "2024-01-00",
                             "2024-04-31", "2024-1-1",   "24-01-01",   "2024/01/01", "01/01/2024", "2024-01-01T00:00",
                             "20240101",   "2024-01-011", "+024-01-01", "2024-01-0a", "0000-01-01", "-024-01-01", "NA", ""};
  for (const char* d : bad_dates) {
    try {
      (void)parse_weather(h + d + ",0,30,20,22,60,2\n", "w");
      mini_test::fail(__FILE__, __LINE__, std::string("data aceita: '") + d + "'");
    } catch (const InputError& e) {
      if (e.line() != 2) mini_test::fail(__FILE__, __LINE__, std::string("linha errada para a data '") + d + "'");
    }
  }
  CHECK(parse_weather(h + "2000-02-29,0,30,20,22,60,2\n", "w").days.size() == 1);
  BAD_WEATHER(h + "2024-01-02,0,30,20,22,60,2\n2024-01-01,0,30,20,22,60,2\n", 3, "does not follow 2024-01-02");  // backwards
  BAD_WEATHER(h + "2024-01-02,0,30,20,22,60,2\n2024-01-02,0,30,20,22,60,2\n", 3, "does not follow 2024-01-02");  // repeated
  BAD_WEATHER(h + "2024-01-01,0,30,20,22,60,2\n2024-01-03,0,30,20,22,60,2\n", 3, "expected 2024-01-02");           // gap
  BAD_WEATHER(h + "2024-02-28,0,30,20,22,60,2\n2024-03-01,0,30,20,22,60,2\n", 3, "expected 2024-02-29");           // skips leap day
  BAD_WEATHER(h + "2023-02-28,0,30,20,22,60,2\n2023-02-29,0,30,20,22,60,2\n", 3, "date");                          // no leap day
  BAD_WEATHER(h + "2023-12-31,0,30,20,22,60,2\n2023-01-01,0,30,20,22,60,2\n", 3, "expected 2024-01-01");           // year wraps wrong
  // Valid across month, year and leap boundaries.
  const Weather w = parse_weather(h + "2023-12-31,0,30,20,22,60,2\n2024-01-01,0,30,20,22,60,2\n2024-01-02,0,30,20,22,60,2\n", "w");
  CHECK_EQ(static_cast<int>(w.days.size()), 3);  // the jump from 01-01 to 02-28 must have failed above if it were checked
}

TEST("hostil série: valores NaN, inf, vazios, com lixo e sem sinal válido em cada coluna") {
  const char* cols[] = {"pr", "Tmax", "Tmin", "Rs", "RH", "u2"};
  const char* base[] = {"0", "30", "20", "22", "60", "2"};
  const char* bad[] = {"nan", "NaN", "inf", "-inf", "Infinity", "1e999", "NA", "null", "1.5x", "1.5 2", "1;5",
                       "0x1p3", "--1", "+5", "1e", "", "  "};
  for (int c = 0; c < 6; ++c) {
    for (const char* v : bad) {
      std::string row = "2024-01-01";
      for (int k = 0; k < 6; ++k) row += std::string(",") + (k == c ? v : base[k]);
      try {
        (void)parse_weather(std::string(kHeader) + row + "\n", "w");
        mini_test::fail(__FILE__, __LINE__, std::string("coluna ") + cols[c] + " aceitou '" + v + "'");
      } catch (const InputError& e) {
        if (e.line() != 2) mini_test::fail(__FILE__, __LINE__, std::string("linha errada, coluna ") + cols[c]);
        if (e.reason().find(cols[c]) == std::string::npos)
          mini_test::fail(__FILE__, __LINE__, std::string("motivo sem o nome da coluna ") + cols[c] + ": " + e.what());
      }
    }
  }
  // ETo of the grid, when present, goes through the same reader.
  const std::string h = "date,pr,Tmax,Tmin,Rs,RH,u2,ETo\n";
  BAD_WEATHER(h + "2024-01-01,0,30,20,22,60,2,nan\n", 2, "'ETo'");
  BAD_WEATHER(h + "2024-01-01,0,30,20,22,60,2,\n", 2, "missing value in column 'ETo'");
  BAD_WEATHER(h + "2024-01-01,0,30,20,22,60,2\n", 2, "expected 8 fields, found 7");
  BAD_WEATHER(std::string(kHeader) + std::string("2024-01-01,0,30,20,22,60,2\0\n", 28), 2, "u2");  // NUL after a number
}

TEST("hostil série: faixas de definição (pr, Rs, u2, RH) nas bordas") {
  const std::string h = kHeader;
  BAD_WEATHER(h + "2024-01-01,-0.001,30,20,22,60,2\n", 2, "pr must be >= 0");
  BAD_WEATHER(h + "2024-01-01,0,30,20,-0.001,60,2\n", 2, "Rs must be >= 0");
  BAD_WEATHER(h + "2024-01-01,0,30,20,22,60,-0.001\n", 2, "u2 must be >= 0");
  BAD_WEATHER(h + "2024-01-01,0,30,20,22,100.001,2\n", 2, "RH outside [0, 100]");
  BAD_WEATHER(h + "2024-01-01,0,30,20,22,-0.001,2\n", 2, "RH outside [0, 100]");
  const Weather ok = parse_weather(h + "2024-01-01,0,30,20,0,0,0\n2024-01-02,0,30,20,0,100,0\n", "w");
  CHECK_EQ(static_cast<int>(ok.days.size()), 2);
}

// --------------------------------------------------- parecer da escolha (c): Tmax < Tmin
TEST("hostil série: escolha (c) Tmax < Tmin é erro de entrada na linha, Tmax == Tmin passa") {
  const std::string h = kHeader;
  BAD_WEATHER(h + "2024-01-01,0,19.9,20,22,60,2\n", 2, "Tmax smaller than Tmin");
  BAD_WEATHER(h + kDay1 + "2024-01-02,0,15,25,22,60,2\n", 3, "Tmax smaller than Tmin");
  CHECK_EQ(static_cast<int>(parse_weather(h + "2024-01-01,0,25,25,22,60,2\n", "w").days.size()), 1);
  // Evidence that the rule is policy and not a need of the model: the FAO-56 daily chain is
  // symmetric in Tmax and Tmin (means and Stefan-Boltzmann average), so it would run with the
  // two swapped and return the same ET0.
  const fao56::Site site{fao56::deg_to_rad(-10.0), 400.0};
  const double ea = fao56::ea_from_rh_mean(30.0, 20.0, 60.0);
  const fao56::Et0Day a = fao56::et0_day(site, fao56::DailyWeather{20, 30.0, 20.0, ea, 2.0, 22.0, 0.0});
  const fao56::Et0Day b = fao56::et0_day(site, fao56::DailyWeather{20, 20.0, 30.0, ea, 2.0, 22.0, 0.0});
  CHECK(a.et0 > 0.0 && b.et0 > 0.0);
  CHECK(std::fabs(a.et0 - b.et0) < 1e-9 * a.et0);
}

// --------------------------------------------------- parecer da escolha (d): ET0 negativa
TEST("hostil run: escolha (d) ET0 negativa vira BalanceError na linha e na data do dia, sem corte") {
  // Synthetic polar winter at latitude -60: almost no sun, no wind, so Rn < 0 and ET0 < 0.
  const std::string polar = std::string(kHeader) + "2024-06-19,0,20,10,4,50,2\n2024-06-20,0,20,10,4,50,2\n2024-06-21,0,20,10,2,50,0\n";
  const Scenario s = parse_scenario(scenario_for(polar, {{"latitude_deg", "-60"}}), "polar.cenario");
  const Weather w = parse_weather(polar, "w.csv");
  // Day by day, to see which days are negative and which are not.
  bool any_negative = false;
  for (const WeatherDay& d : w.days) {
    const double ea = fao56::ea_from_rh_mean(d.tmax_c, d.tmin_c, d.rh_pct);
    const fao56::Site site{fao56::deg_to_rad(s.latitude_deg), s.altitude_m};
    const fao56::Et0Day e = fao56::et0_day(site, fao56::DailyWeather{day_of_year(d.date), d.tmax_c, d.tmin_c, ea, d.u2_ms, d.rs_mj, 0.0});
    if (e.et0 < 0.0) any_negative = true;
  }
  CHECK(any_negative);
  try {
    (void)run(s, w);
    mini_test::fail(__FILE__, __LINE__, "esperava BalanceError");
  } catch (const BalanceError& e) {
    CHECK(e.line() >= 2 && e.line() <= 4);
    CHECK(e.reason().find("negative") != std::string::npos);
    CHECK(e.reason().find("2024-06-") != std::string::npos);
    CHECK(e.source() == "w.csv");
  }
  // No CSV comes out of a failed run: run_file would throw before to_csv, here to_csv is not reached.
  // kc_max = 0 turns the evaporation off: e_pot = 0 * ET0 = -0, which is not < 0, and the run goes on.
  const Scenario dry = parse_scenario(scenario_for(polar, {{"latitude_deg", "-60"}, {"kc_max", "0"}}), "polar.cenario");
  const Result r = run(dry, w);
  CHECK_EQ(static_cast<int>(r.days.size()), 3);
}

// ------------------------------------------------------------------------- run invariants

// ------------------------------------------------------------------------- run invariants
TEST("hostil run: o mesmo cenário duas vezes dá o mesmo CSV, byte a byte, e o mesmo hash do ledger") {
  const std::string weather = weather_of(60);
  const Scenario s = parse_scenario(scenario_for(weather), "s");
  const Weather w = parse_weather(weather, "w");
  const Result a = run(s, w);
  const Result b = run(s, w);
  CHECK(a.ledger_hash == b.ledger_hash && a.ledger_hash != 0);
  CHECK(to_csv(s, w, a) == to_csv(s, w, b));
  CHECK(csv_of(weather) == csv_of(weather));
  CHECK(csv_of(weather) == to_csv(s, w, a));
}

TEST("hostil run: o CSV tem uma linha por dia, as colunas do cabeçalho em toda linha e o rodapé de kCsvFooter") {
  const std::string csv = csv_of(weather_of(45));
  const std::vector<std::string> rows = lines_of(csv);
  CHECK_EQ(static_cast<int>(rows.size()), 1 + 45 + kCsvFooterCount);
  CHECK(!csv.empty() && csv.back() == '\n');  // last line ends with LF
  CHECK(csv.find('\r') == std::string::npos);
  if (static_cast<int>(rows.size()) != 1 + 45 + kCsvFooterCount) return;
  for (int i = 0; i < kCsvFooterCount; ++i) {
    const std::string& line = rows[rows.size() - kCsvFooterCount + static_cast<std::size_t>(i)];
    CHECK(line.rfind(std::string("# ") + kCsvFooter[i] + " = ", 0) == 0);
  }
  CHECK(rows.back().rfind("# ledger_fnv1a64 = ", 0) == 0 && rows.back().size() == std::string("# ledger_fnv1a64 = ").size() + 16);
  CHECK(rows[rows.size() - kCsvFooterCount] == "# format = 1");
  CHECK(rows[rows.size() - kCsvFooterCount + 1] == "# scenario = hostil");
  for (std::size_t i = 0; i + kCsvFooterCount < rows.size(); ++i) {
    int commas = 0;
    for (char c : rows[i]) commas += (c == ',');
    CHECK_EQ(commas, kCsvColumnCount - 1);
  }
}

TEST("hostil run: série de um dia e de um ano bissexto inteiro rodam e fecham") {
  CHECK(!csv_of(std::string(kHeader) + kDay1).empty());
  std::string year = kHeader;
  Date d{2024, 1, 1};
  for (int i = 0; i < 366; ++i, d = next_day(d)) year += format_date(d) + "," + (i % 5 == 0 ? "8" : "0") + ",30,20,22,60,2\n";
  const Scenario s = parse_scenario(scenario_for(year), "s");
  const Weather w = parse_weather(year, "w");
  const Result r = run(s, w);
  CHECK_EQ(static_cast<int>(r.days.size()), 366);
  CHECK_EQ(r.days.back().doy, 366);
  for (const DayRow& row : r.days) {
    CHECK(row.water.storage_end == row.water.storage_start + row.water.rain - row.water.runoff + row.water.applied -
                                       row.water.evaporation - row.water.transpiration - row.water.drainage);
    CHECK(row.kr >= 0.0 && row.kr <= 1.0);
  }
}

TEST("hostil run: valores extremos válidos (chuva enorme, vento zero, RH 0 e 100) fecham o balanço sem erro") {
  std::string t = kHeader;
  t += "2024-03-01,0,35,15,30,0,0\n";
  t += "2024-03-02,1000,25,24,0,100,0\n";
  t += "2024-03-03,0.001,40,5,35,100,20\n";
  t += "2024-03-04,0,25,25,10,50,2\n";
  const Scenario s = parse_scenario(scenario_for(t, {{"latitude_deg", "-5"}}), "s");
  const Weather w = parse_weather(t, "w");
  const Result r = run(s, w);
  CHECK_EQ(static_cast<int>(r.days.size()), 4);
  CHECK(r.days[1].water.drainage > 0);  // 1000 mm of rain on a 60 mm profile drains
  for (const DayRow& row : r.days) CHECK(row.theta >= s.theta_dry - 1e-12 && row.theta <= s.theta_fc + 1e-12);
}

TEST("hostil run: cenário montado em código com name ou weather vazio e série sem dias é recusado por run()") {
  // parse_scenario cannot produce these (empty value is caught first), but run() is public and
  // check_scenario guards it; without these checks a nameless scenario would write "# scenario = ".
  const Weather w = parse_weather(kBaseWeatherText, "w.csv");
  const Scenario s = parse_scenario(valid_scenario(), "s.cenario");
  Scenario no_name = s;
  no_name.name.clear();
  expect_input(__FILE__, __LINE__, [&] { (void)run(no_name, w); }, L("name"), "name is empty");
  Scenario no_weather = s;
  no_weather.weather.clear();
  expect_input(__FILE__, __LINE__, [&] { (void)run(no_weather, w); }, L("weather"), "weather is empty");
  Weather empty;
  empty.source = "vazia.csv";
  expect_input(__FILE__, __LINE__, [&] { (void)run(s, empty); }, 0, "no daily rows");
  Scenario wrong_format = s;
  wrong_format.format = 2;
  expect_input(__FILE__, __LINE__, [&] { (void)run(wrong_format, w); }, L("format"), "not supported");
  Scenario reversed = s;
  std::swap(reversed.start_date, reversed.end_date);
  expect_input(__FILE__, __LINE__, [&] { (void)run(reversed, w); }, L("end_date"), "before start_date");
  // Dates that parse_date would refuse, set in code: run() checks them again.
  Scenario bad_start = s;
  bad_start.start_date = Date{2023, 2, 29};
  expect_input(__FILE__, __LINE__, [&] { (void)run(bad_start, w); }, L("start_date"), "start_date is not a valid date");
  Scenario bad_end = s;
  bad_end.end_date = Date{2024, 13, 1};
  expect_input(__FILE__, __LINE__, [&] { (void)run(bad_end, w); }, L("end_date"), "end_date is not a valid date");
}

// ------------------------------------------------------------------ new rule: format = 1
TEST("hostil cenário: format é o inteiro 1; outro valor é recusado antes das demais chaves") {
  CHECK_EQ(parse_scenario(valid_scenario(), "s").format, 1);
  const char* bad[] = {"0", "2", "-1", "10", "1.0", "1e0", "abc", "1 2", "0x1", "99999999999", "+1"};
  for (const char* v : bad) BAD_SCENARIO(scenario_with("format", v), L("format"), "format");
  BAD_SCENARIO(scenario_with("format", ""), L("format"), "format must be the integer 1");
  BAD_SCENARIO(without(valid_scenario(), "format"), 0, "missing key(s): format");
  // A file of another format is reported by its format line, not by a key this build does not know
  // or by a value of the old format: the format is read first.
  const std::string future = "chave_do_futuro = 3\n" + scenario_with("format", "2");
  BAD_SCENARIO(future, 2, "format 2 is not supported");
  BAD_SCENARIO("name = Maiúscula\n" + scenario_with("format", "3"), 2, "format 3 is not supported");
  // The same file with format = 1 is only an unknown-key error: the format rule is what changed the message.
  BAD_SCENARIO("chave_do_futuro = 3\n" + valid_scenario(), 1, "unknown key 'chave_do_futuro'");
}

// ----------------------------------------------------------------- new rule: name pattern
TEST("hostil cenário: name só aceita [a-z0-9][a-z0-9.-]* com até 64 caracteres") {
  const char* good[] = {"a", "0", "9a", "a.b", "a-b", "a.b-c1", "sintetico", "x.y.z", "a-", "a."};
  for (const char* v : good) CHECK(parse_scenario(scenario_with("name", v), "s").name == v);
  const char* bad[] = {"A", "Hostil", "aB", "a_b", "a b", "a/b", "a\\b", "a:b", "a,b", "a=b", ".a", "-a", ".", "-",
                       "cen\xC3\xA1rio", "x\xFF\xFE", "a\tb", "ａ", "a\"b", "a;b"};
  for (const char* v : bad) {
    try {
      (void)parse_scenario(scenario_with("name", v), "s");
      mini_test::fail(__FILE__, __LINE__, std::string("name aceito: '") + v + "'");
    } catch (const InputError& e) {
      if (e.line() != L("name") || e.reason().find("name") == std::string::npos)
        mini_test::fail(__FILE__, __LINE__, std::string("erro sem a linha do name para '") + v + "': " + e.what());
    }
  }
  CHECK(parse_scenario(scenario_with("name", std::string(64, 'a')), "s").name.size() == 64);
  BAD_SCENARIO(scenario_with("name", std::string(65, 'a')), L("name"), "longer than 64");
  BAD_SCENARIO(scenario_with("name", std::string(1000, 'a')), L("name"), "longer than 64");
  BAD_SCENARIO(scenario_with("name", std::string("a\0b", 3)), L("name"), "name");
  // A run of an accepted name writes it as is in the footer; the footer line cannot be forged.
  const std::string csv = csv_of(std::string(kHeader) + kDay1, {{"name", "a.b-c1"}});
  CHECK(csv.find("\n# scenario = a.b-c1\n") != std::string::npos);
}

// ---------------------------------------------------------------- new rule: start and end
TEST("hostil cenário: start_date e end_date inválidas, fora de ordem ou iguais") {
  const char* bad_dates[] = {"2023-02-29", "2024-02-30", "2100-02-29", "2024-13-01", "2024-00-10", "2024-01-00",
                             "2024-1-1",   "01/01/2024", "2024/01/01", "20240101",   "2024-01-01T00:00", " 2024-01-0x"};
  for (const char* v : bad_dates) {
    BAD_SCENARIO(scenario_with("start_date", v), L("start_date"), "not a valid YYYY-MM-DD");
    BAD_SCENARIO(scenario_with("end_date", v), L("end_date"), "not a valid YYYY-MM-DD");
  }
  BAD_SCENARIO(scenario_with("start_date", ""), L("start_date"), "empty value");
  BAD_SCENARIO(without(valid_scenario(), "end_date"), 0, "missing key(s): end_date");
  BAD_SCENARIO(without(valid_scenario(), "start_date"), 0, "missing key(s): start_date");
  BAD_SCENARIO(build({{"start_date", "2024-01-02"}, {"end_date", "2024-01-01"}}), L("end_date"), "before start_date");
  BAD_SCENARIO(build({{"start_date", "2024-03-01"}, {"end_date", "2024-02-29"}}), L("end_date"), "before start_date");
  BAD_SCENARIO(build({{"start_date", "2025-01-01"}, {"end_date", "2024-12-31"}}), L("end_date"), "before start_date");
  const Scenario one = parse_scenario(build({{"start_date", "2024-02-29"}, {"end_date", "2024-02-29"}}), "s");
  CHECK(one.start_date == one.end_date);  // a one-day run is valid
}

TEST("hostil run: start_date e end_date fora da série são recusadas na linha da chave certa") {
  const std::string w = weather_of(20);  // 2024-02-20 to 2024-03-10
  expect_input(__FILE__, __LINE__, [&] { (void)csv_of(w, {{"start_date", "2024-02-19"}}); }, L("start_date"), "start_date 2024-02-19 is not in the series");
  expect_input(__FILE__, __LINE__, [&] { (void)csv_of(w, {{"start_date", "2024-03-11"}, {"end_date", "2024-03-12"}}); }, L("start_date"), "start_date 2024-03-11 is not in the series");
  expect_input(__FILE__, __LINE__, [&] { (void)csv_of(w, {{"end_date", "2024-03-11"}}); }, L("end_date"), "end_date 2024-03-11 is not in the series");
  expect_input(__FILE__, __LINE__, [&] { (void)csv_of(w, {{"start_date", "2023-02-20"}, {"end_date", "2024-03-10"}}); }, L("start_date"), "(2024-02-20 to 2024-03-10)");
  // Edges inside the series are valid.
  CHECK_EQ(static_cast<int>(parse_weather(w, "w").days.size()), 20);
  const std::string edge = csv_of(w, {{"start_date", "2024-02-20"}, {"end_date", "2024-03-10"}});
  CHECK_EQ(static_cast<int>(lines_of(edge).size()), 1 + 20 + kCsvFooterCount);
}

TEST("hostil run: o intervalo roda só os dias pedidos, com theta_initial no começo do start_date") {
  const std::string w = weather_of(40);  // 2024-02-20 (leap year) to 2024-03-30
  const std::string csv = csv_of(w, {{"start_date", "2024-02-28"}, {"end_date", "2024-03-02"}});
  const std::vector<std::string> rows = lines_of(csv);
  CHECK_EQ(static_cast<int>(rows.size()), 1 + 4 + kCsvFooterCount);  // 02-28, 02-29, 03-01, 03-02
  if (rows.size() < 6) return;
  CHECK(rows[1].rfind("2024-02-28,", 0) == 0);
  CHECK(rows[2].rfind("2024-02-29,", 0) == 0);
  CHECK(rows[4].rfind("2024-03-02,", 0) == 0);
  const Scenario s = parse_scenario(scenario_for(w, {{"start_date", "2024-02-28"}, {"end_date", "2024-02-28"}}), "s");
  const Result r = run(s, parse_weather(w, "w"));
  CHECK_EQ(static_cast<int>(r.days.size()), 1);
  // theta_initial = 0.27 over 0.25 m on 1 m2 is 67.5 mm = 67500 mL at the start of the first day.
  CHECK_EQ(static_cast<long long>(r.days[0].water.storage_start), 67500LL);
  // Same rows as the series cut at the interval (the footer differs by the series hash).
  std::string cut = kHeader;
  const std::vector<std::string> all = lines_of(w);
  for (std::size_t i = 1; i < all.size(); ++i)
    if (all[i].rfind("2024-02-28", 0) == 0 || all[i].rfind("2024-02-29", 0) == 0 || all[i].rfind("2024-03-01", 0) == 0 ||
        all[i].rfind("2024-03-02", 0) == 0)
      cut += all[i] + "\n";
  CHECK(body(csv_of(cut)) == body(csv));
  // The rest of the series is not run, but it is still checked: a bad row outside the interval is an error.
  std::string broken = w;
  broken += "2024-03-31,0,30,20,22,101,2\n";
  BAD_WEATHER(broken, 42, "RH outside [0, 100]");
}

// ------------------------------------------------------------- new rule: weather_sha256
TEST("hostil série: SHA-256 do texto tem os vetores conhecidos e só normaliza BOM inicial e CRLF") {
  CHECK(text_sha256("") == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855");
  CHECK(text_sha256("abc") == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad");
  CHECK(text_sha256("a\nb") == text_sha256("a\r\nb"));
  CHECK(text_sha256("a\nb") == text_sha256("\xEF\xBB\xBF" "a\r\nb"));
  CHECK(text_sha256("a\nb") != text_sha256("a\rb"));                   // a lone CR is kept
  CHECK(text_sha256("a\nb") != text_sha256("a\n\rb"));
  CHECK(text_sha256("a") != text_sha256("a\n"));                        // final newline is text
  CHECK(text_sha256("a") != text_sha256("a\xEF\xBB\xBF"));              // BOM only at the start
  CHECK(text_sha256("a") != text_sha256("\xEF\xBB\xBF\xEF\xBB\xBF" "a"));  // only one BOM is removed
  CHECK(text_sha256("a\r\r\nb") != text_sha256("a\nb"));
  CHECK(text_sha256("a b") != text_sha256("a  b"));
  CHECK_EQ(static_cast<int>(text_sha256("x").size()), 64);
  CHECK(normalized_text("\xEF\xBB\xBF" "a\r\nb\r") == "a\nb\r");
}

TEST("hostil cenário: weather_sha256 com 63, 65 ou 64 dígitos fora de [0-9a-f] é recusado") {
  const std::string good = text_sha256("x");
  BAD_SCENARIO(scenario_with("weather_sha256", good.substr(1)), L("weather_sha256"), "64 lowercase hex");
  BAD_SCENARIO(scenario_with("weather_sha256", good + "0"), L("weather_sha256"), "64 lowercase hex");
  BAD_SCENARIO(scenario_with("weather_sha256", "0x" + good.substr(2)), L("weather_sha256"), "64 lowercase hex");
  BAD_SCENARIO(scenario_with("weather_sha256", std::string(63, 'a') + "g"), L("weather_sha256"), "64 lowercase hex");
  BAD_SCENARIO(scenario_with("weather_sha256", std::string(64, 'A')), L("weather_sha256"), "64 lowercase hex");
  BAD_SCENARIO(scenario_with("weather_sha256", "sha256:" + good), L("weather_sha256"), "64 lowercase hex");
  BAD_SCENARIO(scenario_with("weather_sha256", ""), L("weather_sha256"), "empty value");
  BAD_SCENARIO(without(valid_scenario(), "weather_sha256"), 0, "missing key(s): weather_sha256");
  CHECK(parse_scenario(scenario_with("weather_sha256", good), "s").weather_sha256 == good);
  CHECK(parse_scenario(scenario_with("weather_sha256", std::string(64, '0')), "s").weather_sha256.size() == 64);
}

TEST("hostil run: série diferente da do weather_sha256 é recusada na linha da chave, mesmo com um byte só") {
  const std::string w = weather_of(10);
  const std::string scenario = scenario_for(w);
  CHECK(!csv_text(scenario, w).empty());  // control: the matching series runs
  const std::string changed[] = {replace_all(w, ",0,31,21,", ",0.1,31,21,"),  // one value of rain
                                 w.substr(0, w.size() - 1),                    // no final newline
                                 w + "\n",                                      // one blank line more
                                 "# nota\n" + w,                                // a comment more
                                 replace_all(w, "date,pr", "date, pr"),         // a space in the header
                                 replace_all(w, "\n", "\r\n").substr(0, replace_all(w, "\n", "\r\n").size() - 2)};
  for (const std::string& v : changed) {
    expect_input(__FILE__, __LINE__, [&] { (void)csv_text(scenario, v); }, L("weather_sha256"), "weather_sha256 does not match");
  }
  // A one-digit change of the declared hash is the same error.
  std::string other = text_sha256(w);
  other[10] = other[10] == '0' ? '1' : '0';
  expect_input(__FILE__, __LINE__, [&] { (void)csv_text(scenario_for(w, {{"weather_sha256", other}}), w); }, L("weather_sha256"),
               "does not match the series w.csv");
  // The message carries the real hash, so the user can fix the scenario.
  try {
    (void)csv_text(scenario_for(w, {{"weather_sha256", other}}), w);
  } catch (const InputError& e) {
    CHECK(e.reason().find(text_sha256(w)) != std::string::npos);
  }
}

TEST("hostil run: scenario_sha256 do rodapé é o do texto do cenário, igual com CRLF e BOM e diferente com um comentário") {
  const std::string w = std::string(kHeader) + kDay1 + kDay2;
  const std::string lf = scenario_for(w);
  auto footer = [&](const std::string& scenario_text, const char* key) {
    const std::vector<std::string> rows = lines_of(csv_text(scenario_text, w));
    for (const std::string& r : rows)
      if (r.rfind(std::string("# ") + key + " = ", 0) == 0) return r.substr(std::string(key).size() + 5);
    return std::string("<sem a linha>");
  };
  CHECK(footer(lf, "scenario_sha256") == text_sha256(lf));
  CHECK(footer(lf, "weather_sha256") == text_sha256(w));
  CHECK(footer(replace_all(lf, "\n", "\r\n"), "scenario_sha256") == footer(lf, "scenario_sha256"));
  CHECK(footer("\xEF\xBB\xBF" + lf, "scenario_sha256") == footer(lf, "scenario_sha256"));
  CHECK(footer("# comentário\n" + lf, "scenario_sha256") != footer(lf, "scenario_sha256"));
  CHECK(footer(replace_all(lf, "kc_max = 1.2", "kc_max = 1.3"), "scenario_sha256") != footer(lf, "scenario_sha256"));
  // The CSV of the CRLF scenario is the same bytes as the LF one.
  CHECK(csv_text(replace_all(lf, "\n", "\r\n"), w) == csv_text(lf, w));
}

// ------------------------------------------------------------------ B2: README = código
namespace {

std::string read_readme() {
  for (const char* path : {"README.md", "engine/native/README.md"}) {
    try {
      return read_file(path);
    } catch (const InputError&) {
    }
  }
  mini_test::fail(__FILE__, __LINE__, "engine/native/README.md não encontrado (os testes rodam em engine/native ou na raiz)");
  return "";
}

std::vector<std::string> backticked(const std::string& text) {
  std::vector<std::string> out;
  for (std::size_t i = 0; (i = text.find('`', i)) != std::string::npos;) {
    const std::size_t e = text.find('`', i + 1);
    if (e == std::string::npos) break;
    out.push_back(text.substr(i + 1, e - i - 1));
    i = e + 1;
  }
  return out;
}

template <std::size_t N>
std::string joined(const char* const (&v)[N]) {
  std::string s;
  for (std::size_t i = 0; i < N; ++i) s += std::string(i ? "|" : "") + v[i];
  return s;
}
std::string joined(const std::vector<std::string>& v) {
  std::string s;
  for (std::size_t i = 0; i < v.size(); ++i) s += (i ? "|" : "") + v[i];
  return s;
}

}  // namespace

TEST("README: a tabela de chaves, a linha de colunas e a lista do rodapé são as de kScenarioKeys, kCsvColumns e kCsvFooter") {
  const std::vector<std::string> readme = lines_of(read_readme());
  CHECK(!readme.empty());
  // Keys: first cell of every row of the table that starts with "| Chave |", in order.
  std::vector<std::string> keys;
  for (std::size_t i = 0; i < readme.size(); ++i) {
    if (readme[i].rfind("| Chave |", 0) != 0) continue;
    for (std::size_t j = i + 2; j < readme.size() && readme[j].rfind("|", 0) == 0; ++j) {
      const std::size_t second = readme[j].find('|', 1);
      for (const std::string& k : backticked(readme[j].substr(0, second))) keys.push_back(k);
    }
    break;
  }
  CHECK(joined(keys) == joined(kScenarioKeys));
  // Columns: the one line that starts with "`date, doy,".
  std::vector<std::string> columns;
  for (const std::string& line : readme)
    if (line.rfind("`date, doy,", 0) == 0) {
      const std::string inner = line.substr(1, line.rfind('`') - 1);
      std::size_t p = 0;
      while (true) {
        const std::size_t q = inner.find(", ", p);
        columns.push_back(inner.substr(p, q == std::string::npos ? std::string::npos : q - p));
        if (q == std::string::npos) break;
        p = q + 2;
      }
      break;
    }
  CHECK(joined(columns) == joined(kCsvColumns));
  // Footer: the numbered list after "O rodapé tem", first backticked word of each item.
  std::vector<std::string> footer;
  for (std::size_t i = 0; i < readme.size(); ++i) {
    if (readme[i].rfind("O rodapé tem", 0) != 0) continue;
    for (std::size_t j = i + 1; j < readme.size() && !readme[j].empty() && readme[j][0] >= '0' && readme[j][0] <= '9'; ++j) {
      const std::vector<std::string> b = backticked(readme[j]);
      if (!b.empty()) footer.push_back(b[0]);
    }
    break;
  }
  CHECK(joined(footer) == joined(kCsvFooter));
  // The scenario example in tests/data uses the same keys: kScenarioKeys has base values (build() fails otherwise).
  CHECK_EQ(static_cast<int>(base_values().size()), kScenarioKeyCount);
  for (int i = 0; i < kScenarioKeyCount; ++i) CHECK(base_values()[static_cast<std::size_t>(i)].first == kScenarioKeys[i]);
}

// ---------------------------------------------------- R8 / QA-2: Exemplo 35 do FAO-56 cap. 7
TEST("QA-2 FAO-56 Exemplo 35: TEW = 18 mm, REW = 8 mm e o Kr da Eq. 74 nos De publicados (tolerância 0,06)") {
  // Source: FAO-1998-FAO56 chapter 7, Example 35, https://www.fao.org/4/x0490e/x0490e0c.htm
  // Sandy loam theta_FC = 0.23, theta_WP = 0.10, Ze = 0.1 m, REW = 8 mm (Table 19), TEW = 18 mm (Eq. 73:
  // 1000 (0.23 - 0.5 * 0.10) 0.1). The scenario takes theta_dry = 0.5 theta_WP = 0.05 (README, base of Eq. 73)
  // and the whole 0.1 m layer as the evaporable layer, which is Ze of the example.
  // Published daily pairs (De at the start of the day in mm, Kr): the example prints De rounded to integer mm
  // and Kr to two decimals, so one mm of De moves Kr by 0.1 and the rounding of De by up to 0.05.
  // Day 10 (De = 18, Kr = 0.05) is left out: De printed 18 is TEW rounded (Kr would be 0 at De = TEW).
  constexpr double kTol = 0.06;
  const Scenario s = parse_scenario(build({{"theta_fc", "0.23"}, {"theta_wp", "0.10"}, {"theta_dry", "0.05"}, {"depth_m", "0.1"},
                                           {"theta_initial", "0.23"}, {"rew_mm", "8"}, {"area_m2", "1"}}), "ex35");
  CHECK(std::fabs(total_evaporable_water_mm(s) - 18.0) < 1e-9);
  CHECK(std::fabs(evaporation_p(s) - 8.0 / 18.0) < 1e-12);
  const struct { double de, kr; } published[] = {{0, 1.00}, {5, 1.00}, {11, 0.70}, {14, 0.40}, {16, 0.20},
                                                 {11, 0.75}, {13, 0.53}, {16, 0.20}, {17, 0.09}};
  for (const auto& row : published) {
    water::SingleLayer layer({water::CellSoil{1.0, 0.1, 0.23, 0.10, 0.05, 100.0}}, {0.23 - row.de / 100.0});
    const water::CellDay c = layer.step_day({0.0}, {{water::Claim{water::Sink::kEvaporation, 0.5, evaporation_p(s)}}}).at(0);
    const double kr = c.reduction.at(0);
    const double eq74 = row.de <= 8.0 ? 1.0 : (18.0 - row.de) / (18.0 - 8.0);
    if (std::fabs(kr - row.kr) > kTol)
      mini_test::fail(__FILE__, __LINE__, "De = " + std::to_string(row.de) + ": Kr " + std::to_string(kr) + " contra o publicado " + std::to_string(row.kr));
    if (std::fabs(kr - eq74) > 1e-3)
      mini_test::fail(__FILE__, __LINE__, "De = " + std::to_string(row.de) + ": Kr " + std::to_string(kr) + " contra a Eq. 74 " + std::to_string(eq74));
  }
}

TEST("QA-2 FAO-56 Exemplo 35: na secagem do cenário com o solo do exemplo o Kr diário é o da Eq. 74 sobre a depleção do início do dia") {
  // 25 dry days, Kc max = 1.20 (FAO-56 Example 31); soil and drying as in Example 35; theta_initial = theta_FC (De = 0, as after the wetting of day 1).
  std::string dry = kHeader;
  Date d{2024, 3, 1};
  for (int i = 0; i < 25; ++i, d = next_day(d)) dry += format_date(d) + ",0,32,21,20,60,2\n";
  const Scenario s = parse_scenario(scenario_for(dry, {{"theta_fc", "0.23"}, {"theta_wp", "0.10"}, {"theta_dry", "0.05"},
                                                       {"depth_m", "0.1"}, {"theta_initial", "0.23"}, {"rew_mm", "8"},
                                                       {"kc_max", "1.2"}, {"latitude_deg", "-8"}}), "ex35");
  const Weather w = parse_weather(dry, "w");
  const Result r = run(s, w);
  CHECK_EQ(static_cast<int>(r.days.size()), 25);
  const double fc_mm = 0.23 * 0.1 * 1000.0;  // 23 mm
  bool crossed_rew = false, reached_zero = false;
  double previous_kr = 1.0;
  for (const DayRow& row : r.days) {
    const double de = fc_mm - static_cast<double>(row.water.storage_start) / 1000.0;  // 1 mm = 1000 mL on 1 m2
    const double eq74 = de <= 8.0 ? 1.0 : (de >= 18.0 ? 0.0 : (18.0 - de) / (18.0 - 8.0));
    if (std::fabs(row.kr - eq74) > 2e-3)
      mini_test::fail(__FILE__, __LINE__, "dia " + format_date(row.weather.date) + ": Kr " + std::to_string(row.kr) + " contra Eq. 74 " + std::to_string(eq74));
    CHECK(row.kr <= previous_kr + 1e-12);  // drying without rain never raises Kr
    previous_kr = row.kr;
    CHECK(row.evaporation_mm <= row.kr * row.e_pot_mm + 1e-3);
    if (de > 8.0) crossed_rew = true;
    if (row.kr == 0.0) reached_zero = true;
  }
  CHECK(crossed_rew);   // the series is long enough to pass REW, so the test is not trivial
  CHECK(reached_zero);  // and De reaches TEW
}
