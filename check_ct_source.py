"""Optional online comparison against full-scroll scan samples, separate from the CT cube download."""
import argparse
import ctypes
import ctypes.util
import hashlib
import urllib.request

import numpy as np

from fetch_ct import CUBES, load_ct


def _decode_chunk(body):
    library = ctypes.util.find_library("blosc")
    if not library:
        raise RuntimeError("Scroll 5 checks need libblosc (e.g. libblosc1 on Debian)")
    decompress = ctypes.CDLL(library).blosc_decompress_ctx
    decompress.argtypes = [ctypes.c_char_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
    decompress.restype = ctypes.c_int
    result = np.empty((128,) * 3, dtype="<u2")
    if decompress(body, result.ctypes.data, result.nbytes, 1) != result.nbytes:
        raise ValueError("wrong decoded Zarr chunk size")
    return result


def compare(directory, cube):
    volume = load_ct(directory, cube)
    meta = CUBES[cube]
    sample = meta["source_check"]
    url = sample["source_url"]
    request = urllib.request.Request(url)
    span = sample["source_range_start_length"]
    origin = np.array(meta["origin_zyx"])
    center = origin + np.array(volume.shape) // 2
    if span:
        # The pinned source TIFFs have one uncompressed little-endian 16-bit strip.
        width = {"s1": 8096, "s3": 3400}[cube[:2]]
        start = 368 + 2 * width * (center[1] - 16)
        size = 32 * 2 * width
        if span != [start, size] or int(url.split("/")[-1].split(".")[0]) != center[0]:
            raise ValueError("unexpected TIFF sample position")
        request.add_header("Range", f"bytes={start}-{start + size - 1}")
    else:
        index = center // 128
        if not url.endswith("/" + "/".join(map(str, index))):
            raise ValueError("unexpected Zarr chunk position")
    with urllib.request.urlopen(request, timeout=120) as response:
        if response.status != (206 if span else 200):
            raise ValueError("unexpected scan response")
        body = response.read(6 * 1024**2)
    if hashlib.sha256(body).hexdigest() != sample["raw_bytes_sha256"]:
        raise ValueError("scan source SHA-256 mismatch")
    if span:
        x = origin[2]
        raw = np.frombuffer(body, "<u2").reshape(1, 32, width)[:, :, x:x + volume.shape[2]]
        local = np.array([center[0], center[1] - 16, x]) - origin
    else:
        raw = _decode_chunk(body)
        local = index * 128 - origin
    if local.tolist() != sample["local_origin_zyx"] or list(raw.shape) != sample["shape"]:
        raise ValueError("sample metadata mismatch")
    region = tuple(slice(i, i + n) for i, n in zip(local, raw.shape))
    if not np.array_equal((raw // 257).astype(np.uint8), volume[region]):
        raise ValueError("scan intensities differ")
    return raw.size


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="ct", help="directory containing the verified TIFFs")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("cubes", nargs="*")
    args = parser.parse_args()
    if bool(args.cubes) == args.all or any(c not in CUBES for c in args.cubes):
        parser.error("choose one or more known cube IDs or --all")
    for cube in args.cubes or CUBES:
        count = compare(args.out, cube)
        print(f"{cube} matched {count:,} voxels", flush=True)


if __name__ == "__main__":
    main()
