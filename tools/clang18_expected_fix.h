/* clang 18 + libstdc++ 13: expose std::expected in C++23 units only. */
#if defined(__cplusplus) && __cplusplus > 202002L
#undef __cpp_concepts
#define __cpp_concepts 202002L
#endif
