#pragma once

#include <cmath>

namespace irodori {

// UCRT and glibc can differ by one ulp in the float functions. Quantization can amplify that
// difference in later layers. Keep the tensors and vector kernels at their original precision.
#ifdef IRODORI_PORTABLE_MATH
namespace scalar {

inline float exp(float x) { return (float) std::exp((double) x); }
inline float log(float x) { return (float) std::log((double) x); }
inline float log1p(float x) { return (float) std::log1p((double) x); }
inline float expm1(float x) { return (float) std::expm1((double) x); }
inline float tanh(float x) { return (float) std::tanh((double) x); }
inline float sin(float x) { return (float) std::sin((double) x); }
inline float cos(float x) { return (float) std::cos((double) x); }
inline float erf(float x) { return (float) std::erf((double) x); }
inline float pow(float x, float y) { return (float) std::pow((double) x, (double) y); }

}  // namespace scalar
#else
namespace scalar = std;
#endif

}  // namespace irodori
