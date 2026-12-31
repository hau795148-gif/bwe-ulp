"""Generate a C11 streaming derivative of the sealed C99 references."""
import hashlib
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parent
REF = ROOT.parent.parent / "reference"

def replace_once(text, before, after):
    assert text.count(before) == 1, before
    return text.replace(before, after)

def generate_graph(text):
    text = '#include "stream.h"\n' + text
    text = replace_once(text, " unsigned char h[SHA256_DIGEST_LENGTH];", " if (!out) return;\n unsigned char h[SHA256_DIGEST_LENGTH];")
    start = text.index("int bl_v4_exec_from_images(")
    stop = text.index(" if(dn%32", start)
    text = text[:start] + """
int stream_graph_load(StreamGraph *graph, const char *desc, const char *rom) {
    return bl_load(desc, &graph->descriptor, &graph->descriptor_size, 512) ||
           bl_load(rom, &graph->rom, &graph->rom_size, 8192);
}
int stream_graph(const int32_t *features, StreamGraph *graph, int32_t **logits_out) {
    const int T = 1;
    FILE *trace = NULL;
    const unsigned char *desc = graph->descriptor, *rom = graph->rom;
    size_t dn = graph->descriptor_size, rn = graph->rom_size;
    *logits_out = NULL;
""" + text[stop:]
    start = text.index("   int32_t*pad=bl_alloc(T+4,288,1);")
    stop = text.index("   bl_dr_op(trace,ix,\"TEMP_DW_Q20\"", start)
    text = text[:start] + """
   int32_t *out = bl_alloc(1, 9, 32);
   for (int q = 0; q < POOL_WIDTH; ++q) {
    int64_t acc = 0;
    for (int k = 0; k < TEMP_HISTORY; ++k) {
     acc += (int64_t)bl_a16(graph->pooled[k][q]) * (int8_t)rom[z.wbase + q * 5 + k];
    }
    acc += (int64_t)bl_a16(in.data[q]) * (int8_t)rom[z.wbase + q * 5 + 4];
    out[q] = bl_rq(acc, bl_bias(rom, aligned, z.pbase + q), bl_mul(rom, aligned, z.pbase + q));
   }
   memmove(graph->pooled, graph->pooled + 1, (TEMP_HISTORY - 1) * sizeof(graph->pooled[0]));
   memcpy(graph->pooled[TEMP_HISTORY - 1], in.data, sizeof(graph->pooled[0]));
""" + text[stop:]
    return replace_once(text, " free(desc);free(rom);\n", "")

def generate_front(text, rate):
    for variable in ("NFR_g", "cutoff"):
        text = replace_once(text, f"static int {variable}", f"static _Thread_local int {variable}")
    text = replace_once(text, "static int32_t f_r", "static _Thread_local int32_t f_r")
    start = text.index("static void sha(")
    brace = text.index("{", start)
    text = text[:brace+1] + "\n if (!fd) return;" + text[brace+1:]
    text = text[:text.index("int main(")]
    text = replace_once(text, "const uint8_t*silence,int l4){", "const uint8_t*silence,int l4,int64_t*tail){")
    text,n = re.subn(r" int64_t tail\[[^\]]+\]=\{0\};\n", "", text)
    assert n == 1
    text = replace_once(text, "h+((t&&i<", "h+((i<")
    text,n = re.subn(r"if\(t\)pcm\[\(t-1\)\*(?:HOP|240)\+i\]", "pcm[i]", text)
    assert n == 1
    defs = ("80", "28", "20", "128", "2", "N_SRC", "N_ANALYSIS") if rate == 16000 else (
        "240", "180", "60", "480", "6", "v5_src6_coeff", "EQ_AN_Q15")
    keys = ("HOP", "HISTORY", "TAIL", "WINDOW", "RATIO", "SRC", "ANALYSIS")
    return text + "\n" + "".join(f"#define STREAM_{key} {value}\n" for key,value in zip(keys,defs)) + '#include "stream_api.c"\n'

def build(output):
    for rate, directory, frontend, graph in (
        (16000,"native16","native_static.c","native_graph.c"),
        (48000,"v7k48","v7k_static.c","dr_v5_isa_stage_visibility_variant_0.c"),
    ):
        folder = REF / directory
        generated = output / f"front_{rate}.c"
        interp = output / f"graph_{rate}.c"
        generated.write_text(generate_front((folder/frontend).read_text(), rate))
        interp.write_text(generate_graph((folder/graph).read_text()))
        library = output / f"stream_{rate}.so"
        subprocess.run([os.environ.get("CC","cc"), "-O3", "-march=native", "-std=c11", "-shared", "-fPIC",
                        "-I", str(ROOT.parent / "arm/src"), "-I", str(folder), "-I", str(REF/"common"),
                        str(generated),str(interp), "-lcrypto", "-o", str(library)], check=True)
