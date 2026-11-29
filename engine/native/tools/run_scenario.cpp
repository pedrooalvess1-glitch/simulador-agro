// run_scenario.cpp — command line runner of a reference scenario without a crop.
//
//   run_scenario <scenario> [-o <output.csv>]
//
// Without -o the CSV goes to standard output (binary mode on Windows, so the bytes and their
// hash are the same as on Linux). The output file is written only after the whole run succeeds.
// Exit codes:
//   0  ok
//   1  wrong usage, or the output cannot be written
//   2  invalid input (file, line and reason on standard error)
//   3  the water balance failed on a day (file, line of the day and reason)
//   4  internal error (a defect of the program, not of the input)
#include <cstdio>
#include <exception>
#include <string>

#include "agro/scenario.hpp"

#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif

namespace {

int usage(const char* why) {
  std::fprintf(stderr, "run_scenario: %s\nusage: run_scenario <scenario> [-o <output.csv>]\n", why);
  return 1;
}

bool write_all(std::FILE* f, const std::string& data) {
  return std::fwrite(data.data(), 1, data.size(), f) == data.size() && std::fflush(f) == 0;
}

}  // namespace

int main(int argc, char** argv) {
  std::string scenario, output;
  bool have_scenario = false, have_output = false;
  for (int i = 1; i < argc; ++i) {
    const std::string a = argv[i];
    if (a == "-o") {
      if (have_output) return usage("-o given twice");
      if (i + 1 >= argc) return usage("-o needs a file name");
      output = argv[++i];
      if (output.empty()) return usage("-o needs a file name");
      have_output = true;
    } else if (!a.empty() && a[0] == '-') {
      return usage(("unknown option '" + a + "'").c_str());
    } else {
      if (have_scenario) return usage("more than one scenario");
      scenario = a;
      have_scenario = true;
    }
  }
  if (!have_scenario || scenario.empty()) return usage("missing scenario");

  std::string csv;
  try {
    csv = agro::scenario::run_file(scenario);
  } catch (const agro::scenario::InputError& e) {
    std::fprintf(stderr, "run_scenario: invalid input: %s\n", e.what());
    return 2;
  } catch (const agro::scenario::BalanceError& e) {
    std::fprintf(stderr, "run_scenario: water balance failed: %s\n", e.what());
    return 3;
  } catch (const std::exception& e) {
    std::fprintf(stderr, "run_scenario: internal error: %s\n", e.what());
    return 4;
  } catch (...) {
    std::fprintf(stderr, "run_scenario: internal error\n");
    return 4;
  }

  if (have_output) {
    std::FILE* f = std::fopen(output.c_str(), "wb");
    if (f == nullptr) {
      std::fprintf(stderr, "run_scenario: cannot open '%s' for writing\n", output.c_str());
      return 1;
    }
    const bool ok = write_all(f, csv);
    if (std::fclose(f) != 0 || !ok) {
      std::fprintf(stderr, "run_scenario: cannot write '%s'\n", output.c_str());
      return 1;
    }
    return 0;
  }
#ifdef _WIN32
  _setmode(_fileno(stdout), _O_BINARY);
#endif
  if (!write_all(stdout, csv)) {
    std::fprintf(stderr, "run_scenario: cannot write to standard output\n");
    return 1;
  }
  return 0;
}
