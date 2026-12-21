// irodori-cpu: Irodori-TTS v5-Small and its distillations on the CPU.

#include <cstdio>
#include <exception>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#include <vector>
#include <windows.h>
#endif
#include <string>

#include "models.h"
#include "serve.h"
#include "update.h"
#include "version.h"
#include "voice.h"

namespace {

const char * kUsage =
    "usage: irodori-cpu COMMAND ...\n"
    "  worker MODEL [options]           answers JSON Lines on stdin as speech.cpp's speech worker does\n"
    "  serve MODEL [MODEL] [options]    serves OpenAI's speech API over HTTP on 127.0.0.1:8080\n"
    "  say MODEL --text TEXT -o OUT.wav speaks a text into a WAVE file\n"
    "  options MODEL [--json]           lists the options a request and the command line take\n"
    "  pull NAME[:TYPE]...              fetches models or fast-24k and prints their paths\n"
    "  voice [--lufs X | --keep-loudness] [--model MODEL] REF.wav... OUT.voice.gguf\n"
    "                                   makes a voice file from recordings\n"
#ifndef _WIN32
    "  update [--check]                 installs the latest release\n"
#endif
    "  --version\n"
    "MODEL is a .gguf file or one of irodori-tts-v5-mf, irodori-tts-v5, irodori-tts-v5-pdd4 and irodori-tts-v5-pdd2,\n"
    "with :q8_0 (the default) or :f16.\n";

}  // namespace

static int run_command(int argc, char ** argv) {
    const std::string command = argc > 1 ? argv[1] : "";
    if (command == "worker" || command == "say" || command == "serve" || command == "options") return irodori::serve(argc, argv);
    try {
        if (command == "--version" || command == "version") {
            std::printf("irodori-cpu %s\n", IRODORI_CPU_VERSION);
            return 0;
        }
        if (command == "pull") {
            if (argc < 3) throw std::runtime_error("usage: irodori-cpu pull NAME[:TYPE]...");
            for (int i = 2; i < argc; i++) std::printf("%s\n", irodori::pull(argv[i]).u8string().c_str());
            return 0;
        }
        if (command == "voice") return irodori::voice(argc, argv);
#ifdef _WIN32
        if (command == "update") throw std::runtime_error("update is unavailable on Windows; replace the executable manually");
#else
        if (command == "update") return irodori::update(argc, argv);
#endif
        std::fputs(kUsage, command.empty() || command == "--help" || command == "-h" ? stdout : stderr);
        return command.empty() || command == "--help" || command == "-h" ? 0 : 2;
    } catch (const std::exception & e) {
        std::fprintf(stderr, "error: %s\n", e.what());
        return 1;
    }
}

#ifdef _WIN32
int wmain(int argc, wchar_t ** args) {
    _setmode(_fileno(stdin), _O_BINARY);
    _setmode(_fileno(stdout), _O_BINARY);
    std::vector<std::string> utf8(argc);
    std::vector<char *> argv(argc + 1);
    for (int i = 0; i < argc; ++i) {
        const int n = WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, args[i], -1, nullptr, 0, nullptr, nullptr);
        if (n == 0) return 2;
        utf8[i].resize(n);
        WideCharToMultiByte(CP_UTF8, WC_ERR_INVALID_CHARS, args[i], -1, utf8[i].data(), n, nullptr, nullptr);
        argv[i] = utf8[i].data();
    }
    return run_command(argc, argv.data());
}
#else
int main(int argc, char ** argv) { return run_command(argc, argv); }
#endif
