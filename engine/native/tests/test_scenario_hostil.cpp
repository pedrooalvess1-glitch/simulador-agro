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

// A valid scenario, key by key, one per line (line k = key k).
const char* const kKeys[kScenarioKeyCount] = {"name",      "latitude_deg", "altitude_m", "area_m2",
                                              "depth_m",   "theta_fc",     "theta_wp",   "theta_dry",
                                              "theta_initial", "curve_number", "kc_max",   "rew_mm",
                                              "weather"};
const char* const kValues[kScenarioKeyCount] = {"hostil", "-10", "400", "1",  "0.25", "0.30", "0.15",
                                                "0.06",   "0.27", "80", "1.2", "9",   "clima.csv"};

std::string scenario_with(const std::string& key, const std::string& value, const char* eol = "\n") {
  std::string s;
  for (int i = 0; i < kScenarioKeyCount; ++i) {
    s += kKeys[i];
    s += " = ";
    s += (key == kKeys[i]) ? value : std::string(kValues[i]);
    s += eol;
  }
  return s;
}

std::string valid_scenario() { return scenario_with("", ""); }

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

std::string csv_of(const std::string& scenario_text, const std::string& weather_text) {
  const Scenario s = parse_scenario(scenario_text, "s.cenario");
  const Weather w = parse_weather(weather_text, "w.csv");
  return to_csv(s, w, run(s, w));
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
  BAD_SCENARIO("", 0, "missing key(s): name");
  BAD_SCENARIO("   \t \n  \n", 0, "missing key(s)");
  BAD_SCENARIO("# nada\n# aqui\n", 0, "missing key(s)");
  BAD_SCENARIO("\n\n\n", 0, "missing key(s)");
  BAD_SCENARIO(std::string("\xEF\xBB\xBF"), 0, "missing key(s)");  // BOM alone
  CHECK(parse_scenario(valid_scenario(), "s").name == "hostil");   // control: the base text is valid
}

TEST("hostil cenário: chave repetida aponta a segunda linha e a primeira, mesmo com valor igual") {
  BAD_SCENARIO(valid_scenario() + "kc_max = 1.2\n", 14, "repeated (first at line 11)");
  BAD_SCENARIO(valid_scenario() + "name = outro\n", 14, "repeated (first at line 1)");
  BAD_SCENARIO(valid_scenario() + "weather = clima.csv\n", 14, "repeated");
}

TEST("hostil cenário: chave em outra caixa ou com espaço dentro é desconhecida") {
  BAD_SCENARIO(valid_scenario() + "Name = x\n", 14, "unknown key 'Name'");
  BAD_SCENARIO(valid_scenario() + "KC_MAX = 1\n", 14, "unknown key 'KC_MAX'");
  BAD_SCENARIO(valid_scenario() + "kc max = 1\n", 14, "unknown key 'kc max'");
  // The lower-case version of a key that is missing in upper case: missing, not silently accepted.
  std::string t = valid_scenario();
  t.replace(t.find("kc_max"), 6, "Kc_max");
  BAD_SCENARIO(t, 11, "unknown key 'Kc_max'");
}

TEST("hostil cenário: linha sem '=', chave vazia, valor vazio e só o sinal") {
  BAD_SCENARIO(valid_scenario() + "kc_max\n", 14, "key = value");
  BAD_SCENARIO(valid_scenario() + "= 1\n", 14, "key = value");
  BAD_SCENARIO(valid_scenario() + "   =   \n", 14, "key = value");
  BAD_SCENARIO(scenario_with("kc_max", ""), 11, "empty value");
  BAD_SCENARIO(scenario_with("kc_max", "   \t"), 11, "empty value");
  BAD_SCENARIO(scenario_with("name", ""), 1, "empty value");
  BAD_SCENARIO(scenario_with("kc_max", "# 1.2"), 11, "empty value");  // value swallowed by the comment
}

TEST("hostil cenário: valor numérico com lixo, NaN, inf, vírgula, expoente grande e sinal inválido") {
  const char* bad[] = {"1.2abc", "1.2 abc", "1.2.3", "1,2", "1.2,", "nan", "NaN", "-nan", "inf", "-inf",
                       "infinity", "INF", "1e999", "-1e999", "0x10", "1.2e", "--1", "+1.2", "1_0", "١٫٢", "e5", "."};
  for (const char* v : bad) {
    try {
      (void)parse_scenario(scenario_with("kc_max", v), "s");
      mini_test::fail(__FILE__, __LINE__, std::string("kc_max aceitou '") + v + "'");
    } catch (const InputError& e) {
      if (e.line() != 11) mini_test::fail(__FILE__, __LINE__, std::string("linha errada para '") + v + "': " + e.what());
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
  BAD_SCENARIO(scenario_with("kc_max", "1.\r2"), 11, "not a finite number");
  // A BOM in the middle of the text is not skipped.
  BAD_SCENARIO(valid_scenario() + "\xEF\xBB\xBF" + "kc_max = 1\n", 14, "unknown key");
}

TEST("hostil cenário: byte nulo no valor e no nome da chave") {
  BAD_SCENARIO(scenario_with("kc_max", std::string("1.2\0", 4)), 11, "not a finite number");
  BAD_SCENARIO(valid_scenario() + std::string("kc\0max = 1\n", 11), 14, "unknown key");
}

// ------------------------------------------------------------------- scenario file, ranges
TEST("hostil cenário: theta fora de ordem, iguais e fora de [0, 1]") {
  BAD_SCENARIO(scenario_with("theta_wp", "0.30"), 6, "theta_wp < theta_fc");     // wp == fc: reported at the theta_fc line (6)
  BAD_SCENARIO(scenario_with("theta_wp", "0.35"), 6, "theta_wp < theta_fc");     // wp > fc
  BAD_SCENARIO(scenario_with("theta_dry", "0.16"), 7, "theta_dry <= theta_wp");  // dry > wp
  BAD_SCENARIO(scenario_with("theta_dry", "-0.01"), 8, "theta_dry must be >= 0");
  BAD_SCENARIO(scenario_with("theta_fc", "1.01"), 6, "theta_fc must be <= 1");
  BAD_SCENARIO(scenario_with("theta_initial", "0.05"), 9, "theta_initial");       // below dry
  BAD_SCENARIO(scenario_with("theta_initial", "0.31"), 9, "theta_initial");       // above fc
  BAD_SCENARIO(scenario_with("theta_initial", "-0.1"), 9, "theta_initial");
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
  BAD_SCENARIO(scenario_with("rew_mm", buf), 12, "TEW");
  std::snprintf(buf, sizeof buf, "%.17g", std::nextafter(tew, 0.0));
  CHECK(parse_scenario(scenario_with("rew_mm", buf), "s").rew_mm < tew);
  BAD_SCENARIO(scenario_with("rew_mm", "-0.001"), 12, "rew_mm must be >= 0");
  CHECK(parse_scenario(scenario_with("rew_mm", "0"), "s").rew_mm == 0.0);
  CHECK(evaporation_p(parse_scenario(scenario_with("rew_mm", "0"), "s")) == 0.0);
}

TEST("hostil cenário: curve_number fora de (0, 100]") {
  BAD_SCENARIO(scenario_with("curve_number", "0"), 10, "curve_number outside (0, 100]");
  BAD_SCENARIO(scenario_with("curve_number", "-5"), 10, "curve_number outside");
  BAD_SCENARIO(scenario_with("curve_number", "100.0001"), 10, "curve_number outside");
  BAD_SCENARIO(scenario_with("curve_number", "101"), 10, "curve_number outside");
  CHECK(parse_scenario(scenario_with("curve_number", "100"), "s").curve_number == 100.0);
  CHECK(parse_scenario(scenario_with("curve_number", "0.0001"), "s").curve_number == 0.0001);
}

TEST("hostil cenário: latitude, área, profundidade e kc_max nas bordas") {
  BAD_SCENARIO(scenario_with("latitude_deg", "90.0001"), 2, "latitude_deg outside");
  BAD_SCENARIO(scenario_with("latitude_deg", "-91"), 2, "latitude_deg outside");
  CHECK(parse_scenario(scenario_with("latitude_deg", "90"), "s").latitude_deg == 90.0);
  CHECK(parse_scenario(scenario_with("latitude_deg", "-90"), "s").latitude_deg == -90.0);
  BAD_SCENARIO(scenario_with("area_m2", "0"), 4, "area_m2 must be positive");
  BAD_SCENARIO(scenario_with("area_m2", "-1"), 4, "area_m2 must be positive");
  BAD_SCENARIO(scenario_with("depth_m", "0"), 5, "depth_m must be positive");
  BAD_SCENARIO(scenario_with("depth_m", "-0.25"), 5, "depth_m must be positive");
  BAD_SCENARIO(scenario_with("kc_max", "-0.1"), 11, "kc_max must be >= 0");
}

TEST("hostil cenário: name e weather vazios, weather absoluto, '#' no nome") {
  BAD_SCENARIO(scenario_with("weather", "/etc/passwd"), 13, "relative");
  BAD_SCENARIO(scenario_with("weather", "\\\\servidor\\x.csv"), 13, "relative");
  BAD_SCENARIO(scenario_with("weather", "C:\\x.csv"), 13, "relative");
  BAD_SCENARIO(scenario_with("weather", "c:x.csv"), 13, "relative");
  // '#' ends the value: a name with '#' is cut there (documented, DEV choice f).
  CHECK(parse_scenario(scenario_with("name", "a#b"), "s").name == "a");
  // Name with accents and spaces is kept as bytes.
  CHECK(parse_scenario(scenario_with("name", "cenário de teste"), "s").name == "cenário de teste");
}

TEST("limite cenário: weather com '..' e bytes que não são UTF-8 no nome passam sem erro (QA-4, limite conhecido)") {
  // Not a defect for the V2 scope (the path is relative to the scenario folder and the files are the
  // user's own), but the header promises UTF-8 text and nothing checks it. Revisit if scenarios
  // ever come from outside the machine (mod packs).
  CHECK(parse_scenario(scenario_with("weather", "../outro/clima.csv"), "s").weather == "../outro/clima.csv");
  const Scenario s = parse_scenario(scenario_with("name", "x\xFF\xFE"), "s");
  CHECK_EQ(static_cast<int>(s.name.size()), 3);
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

TEST("hostil série: BOM, CRLF, sem fim de linha, espaços e linhas em branco dão o mesmo CSV") {
  const std::string lf = std::string(kHeader) + kDay1 + kDay2;
  const std::string ref = csv_of(valid_scenario(), lf);
  const std::string variants[] = {
      std::string("\xEF\xBB\xBF") + lf,
      replace_all(lf, "\n", "\r\n"),
      lf.substr(0, lf.size() - 1),
      replace_all(lf, "\n", "\r\n").substr(0, replace_all(lf, "\n", "\r\n").size() - 2),
      std::string("\xEF\xBB\xBF") + replace_all(lf, "\n", "\r\n"),
      replace_all(lf, ",", " , "),
      replace_all(lf, ",", ",\t"),
      "# c\n\n" + lf + "\n\n",
      std::string(kHeader) + "# no meio\n" + kDay1 + "\n" + kDay2};
  for (const std::string& v : variants) CHECK(csv_of(valid_scenario(), v) == ref);
  // Numbers written with trailing zeros or exponent give the same CSV as the plain ones.
  CHECK(csv_of(valid_scenario(), replace_all(lf, ",30,20,22,60,2", ",3.0e1,20.000,22,6e1,2.0")) == ref);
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
  const Scenario s = parse_scenario(scenario_with("latitude_deg", "-60"), "polar.cenario");
  const Weather w = parse_weather(std::string(kHeader) + "2024-06-19,0,20,10,4,50,2\n2024-06-20,0,20,10,4,50,2\n2024-06-21,0,20,10,2,50,0\n", "w.csv");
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
  const Scenario dry = parse_scenario(replace_all(scenario_with("latitude_deg", "-60"), "kc_max = 1.2", "kc_max = 0"), "polar.cenario");
  const Result r = run(dry, w);
  CHECK_EQ(static_cast<int>(r.days.size()), 3);
}

// ------------------------------------------------------------------------- run invariants
TEST("hostil run: o mesmo cenário duas vezes dá o mesmo CSV, byte a byte, e o mesmo hash do ledger") {
  const std::string weather = weather_of(60);
  const Scenario s = parse_scenario(valid_scenario(), "s");
  const Weather w = parse_weather(weather, "w");
  const Result a = run(s, w);
  const Result b = run(s, w);
  CHECK(a.ledger_hash == b.ledger_hash && a.ledger_hash != 0);
  CHECK(to_csv(s, w, a) == to_csv(s, w, b));
  CHECK(csv_of(valid_scenario(), weather) == csv_of(valid_scenario(), weather));
  // Parsing twice does not leave state behind either.
  CHECK(csv_of(valid_scenario(), weather) == to_csv(s, w, a));
}

TEST("hostil run: o CSV tem uma linha por dia, o número de colunas do cabeçalho em toda linha e termina nos dois comentários") {
  const std::string csv = csv_of(valid_scenario(), weather_of(45));
  std::size_t lines = 0, pos = 0;
  std::vector<std::string> rows;
  while (pos < csv.size()) {
    const std::size_t e = csv.find('\n', pos);
    CHECK(e != std::string::npos);  // last line ends with LF
    if (e == std::string::npos) break;
    rows.push_back(csv.substr(pos, e - pos));
    pos = e + 1;
    ++lines;
  }
  CHECK_EQ(static_cast<int>(lines), 1 + 45 + 2);
  CHECK(csv.find('\r') == std::string::npos);
  CHECK(rows[rows.size() - 2] == "# scenario = hostil");
  CHECK(rows.back().rfind("# ledger_fnv1a64 = ", 0) == 0 && rows.back().size() == 19 + 16);
  for (std::size_t i = 0; i + 2 < rows.size(); ++i) {
    int commas = 0;
    for (char c : rows[i]) commas += (c == ',');
    CHECK_EQ(commas, kCsvColumnCount - 1);
  }
}

TEST("hostil run: série de um dia e de um ano bissexto inteiro rodam e fecham") {
  CHECK(!csv_of(valid_scenario(), std::string(kHeader) + kDay1).empty());
  std::string year = kHeader;
  Date d{2024, 1, 1};
  for (int i = 0; i < 366; ++i, d = next_day(d)) year += format_date(d) + "," + (i % 5 == 0 ? "8" : "0") + ",30,20,22,60,2\n";
  const Scenario s = parse_scenario(valid_scenario(), "s");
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
  const Scenario s = parse_scenario(scenario_with("latitude_deg", "-5"), "s");
  const Weather w = parse_weather(t, "w");
  const Result r = run(s, w);
  CHECK_EQ(static_cast<int>(r.days.size()), 4);
  CHECK(r.days[1].water.drainage > 0);  // 1000 mm of rain on a 60 mm profile drains
  for (const DayRow& row : r.days) CHECK(row.theta >= s.theta_dry - 1e-12 && row.theta <= s.theta_fc + 1e-12);
}

TEST("hostil run: cenário montado em código com name ou weather vazio e série sem dias é recusado por run()") {
  // parse_scenario cannot produce these (empty value is caught first), but run() is public and
  // check_scenario guards it; without these checks a nameless scenario would write "# scenario = ".
  const Weather w = parse_weather(std::string(kHeader) + kDay1, "w.csv");
  Scenario s = parse_scenario(valid_scenario(), "s.cenario");
  Scenario no_name = s;
  no_name.name.clear();
  expect_input(__FILE__, __LINE__, [&] { (void)run(no_name, w); }, 1, "name is empty");
  Scenario no_weather = s;
  no_weather.weather.clear();
  expect_input(__FILE__, __LINE__, [&] { (void)run(no_weather, w); }, 13, "weather is empty");
  Weather empty;
  empty.source = "vazia.csv";
  expect_input(__FILE__, __LINE__, [&] { (void)run(s, empty); }, 0, "no daily rows");
}
