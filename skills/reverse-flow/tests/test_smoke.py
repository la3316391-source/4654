"""Smoke tests for all reverse-flow scripts.

Verifies: Python compilation, --help output, common module imports,
graceful error handling for bad input, and dependency-aware skip logic.
"""

from __future__ import annotations

import importlib
import os
import pytest
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
PROJECT_ROOT = SCRIPTS_DIR.parent

# Scripts that require capstone/unicorn for meaningful operation
REQUIRES_CAPSTONE = {"rop_finder.py", "shellcode_tools.py"}

# Scripts that need a binary/artifact as first argument (test with --help only)
CLI_SCRIPTS = [
    "apk_deep_scan.py",
    "auto_analyze.py",
    "create_case.py",
    "dex_analyze.py",
    "debugger_bridge.py",
    "dotnet_analyze.py",
    "elf_deep_scan.py",
    "find_crypto.py",
    "ghidra_headless.py",
    "macho_scan.py",
    "pe_deep_scan.py",
    "report_from_triage.py",
    "rop_finder.py",
    "shellcode_tools.py",
    "tool_audit.py",
    "triage_artifact.py",
    "yara_gen.py",
]

COMMON_MODULES = [
    "common.entropy",
    "common.filetype",
    "common.hashes",
    "common.io_utils",
    "common.strings",
    "common.crypto_constants",
]


def _check_capstone() -> bool:
    try:
        importlib.import_module("capstone")
        return True
    except ImportError:
        return False


def _run_py_compile(script: str) -> tuple[bool, str]:
    path = SCRIPTS_DIR / script
    try:
        result = subprocess.run(
            [sys.executable, "-m", "py_compile", str(path)],
            capture_output=True, text=True, timeout=30,
        )
        return result.returncode == 0, result.stderr.strip()
    except subprocess.TimeoutExpired:
        return False, "timeout"
    except (OSError, ValueError) as e:
        return False, str(e)


def _run_help(script: str) -> tuple[bool, str]:
    path = SCRIPTS_DIR / script
    try:
        result = subprocess.run(
            [sys.executable, str(path), "--help"],
            capture_output=True, text=True, timeout=30,
        )
        return result.returncode == 0, result.stdout[:200]
    except subprocess.TimeoutExpired:
        return False, "timeout"
    except (OSError, ValueError) as e:
        return False, str(e)


def _run_bad_input(script: str) -> tuple[bool, str]:
    """Test that the script handles garbage input gracefully (no crash)."""
    path = SCRIPTS_DIR / script
    # Scripts that error out in argparse before touching the file
    scripts_no_file_check = {"create_case.py", "report_from_triage.py", "tool_audit.py", "yara_gen.py"}
    if script in scripts_no_file_check:
        return True, "skipped (no positional file arg)"

    with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as f:
        f.write(b"NOT_A_VALID_BINARY_XXXX")
        tmp_path = f.name
    try:
        result = subprocess.run(
            [sys.executable, str(path), tmp_path],
            capture_output=True, text=True, timeout=60,
            cwd=str(SCRIPTS_DIR),
        )
        # non-zero exit is fine â€” it should NOT crash with a traceback
        crashed = "Traceback (most recent call last)" in result.stderr
        return not crashed, result.stderr[:400] if crashed else result.stdout[:200]
    except subprocess.TimeoutExpired:
        return False, "timeout"
    except (OSError, ValueError) as e:
        return False, str(e)
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


def test_all_scripts_compile():
    """Every standalone script must pass py_compile."""
    has_capstone = _check_capstone()
    failed = []
    for script in CLI_SCRIPTS:
        if script in REQUIRES_CAPSTONE and not has_capstone:
            continue
        ok, err = _run_py_compile(script)
        if not ok:
            failed.append(f"{script}: {err}")
    assert not failed, "Compilation failures:\n" + "\n".join(failed)


def test_all_scripts_help():
    """Every script must display --help without error."""
    has_capstone = _check_capstone()
    failed = []
    for script in CLI_SCRIPTS:
        if script in REQUIRES_CAPSTONE and not has_capstone:
            continue
        ok, out = _run_help(script)
        if not ok:
            failed.append(f"{script}: --help failed ({out})")
        elif "usage:" not in out.lower() and "usageï¼š" not in out.lower():
            failed.append(f"{script}: --help output missing 'usage:'")
    assert not failed, "Help failures:\n" + "\n".join(failed)


def test_all_scripts_bad_input():
    """Every script must handle garbage input without crashing."""
    has_capstone = _check_capstone()
    failed = []
    for script in CLI_SCRIPTS:
        if script in REQUIRES_CAPSTONE and not has_capstone:
            continue
        ok, detail = _run_bad_input(script)
        if not ok:
            failed.append(f"{script}: crashed on bad input â€” {detail}")
    assert not failed, "Crash-on-bad-input:\n" + "\n".join(failed)


def test_elf_deep_scan_truncated_elf_no_crash():
    """Truncated ELF (valid magic, short body) must exit non-zero, not crash."""
    script = SCRIPTS_DIR / "elf_deep_scan.py"
    with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as f:
        f.write(b"\x7fELF" + b"\x02\x01\x01\x00" + b"\x00" * 12)
        tmp_path = f.name
    try:
        result = subprocess.run(
            [sys.executable, str(script), tmp_path],
            capture_output=True, text=True, timeout=60,
            cwd=str(SCRIPTS_DIR),
        )
        assert result.returncode != 0, "expected non-zero exit on truncated ELF"
        assert "Traceback (most recent call last)" not in result.stderr, \
            "truncated ELF must not crash with a Traceback"
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


def test_common_modules_import():
    """All common modules must be importable from the scripts directory."""
    original_cwd = os.getcwd()
    os.chdir(str(SCRIPTS_DIR))
    failed = []
    try:
        if str(SCRIPTS_DIR) not in sys.path:
            sys.path.insert(0, str(SCRIPTS_DIR))
        for mod_name in COMMON_MODULES:
            try:
                importlib.import_module(mod_name)
            except ImportError as e:
                failed.append(f"{mod_name}: {e}")
    finally:
        os.chdir(original_cwd)
    assert not failed, "Common module import failures:\n" + "\n".join(failed)


def test_common_entropy():
    from common.entropy import shannon_entropy
    assert shannon_entropy(b"aaaa") == 0.0  # all-same bytes = zero entropy
    assert shannon_entropy(b"") == 0.0
    assert shannon_entropy(bytes(range(256))) > 7.0


def test_common_hashes():
    from common.hashes import compute_hashes
    result = compute_hashes(b"test")
    assert "md5" in result
    assert "sha1" in result
    assert "sha256" in result
    assert len(result["md5"]) == 32
    assert len(result["sha256"]) == 64


def test_common_filetype():
    from common.filetype import identify_file_type
    # PE
    pe = b"MZ\x00\x00" + b"\x00" * 56 + b"\x40\x00\x00\x00" + b"PE\x00\x00"
    r = identify_file_type(pe)
    assert "PE" in r["type"]

    # ELF
    elf = b"\x7fELF\x02\x01\x01\x00" + b"\x00" * 8 + b"\x03\x00"
    r = identify_file_type(elf)
    assert "ELF" in r["type"]

    # Text file
    r = identify_file_type(b"Hello World")
    assert r["type"] == "unknown"


def test_common_io_utils():
    from common.io_utils import read_file
    with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as f:
        f.write(b"A" * 500)
        tmp_path = f.name
    try:
        data = read_file(tmp_path, max_size=1000)
        assert len(data) == 500
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


def test_common_strings():
    from common.strings import extract_ascii_strings
    data = b"Hello\x00World\x00\xFF\xFEtest\x00\x00"
    result = extract_ascii_strings(data, min_len=3)
    assert "Hello" in result
    assert "World" in result
    assert "test" in result


def test_common_crypto_constants():
    from common.crypto_constants import AES_SBOX, MD5_IV, SHA1_IV, SHA256_IV
    assert len(AES_SBOX) == 16  # first 16 of 256 (full S-box is 256 bytes)
    assert len(MD5_IV) == 16    # 4 dwords Ã— 4 bytes, little-endian
    assert len(SHA1_IV) == 20   # 5 dwords Ã— 4 bytes, big-endian
    assert len(SHA256_IV) == 32  # 8 dwords Ã— 4 bytes, big-endian


def test_debugger_bridge_sizeof_image_offset():
    """Regression guard: generated debugger scripts must read SizeOfImage at e_lfanew+0x50."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "debugger_bridge", SCRIPTS_DIR / "debugger_bridge.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    templates = mod.TEMPLATES

    mem = templates["memory_dump"]["script"]
    assert 'size_of_image = struct.unpack_from("<I", pe_header, 0x50)' in mem, \
        "memory_dump: SizeOfImage must be read at e_lfanew + 0x50"

    esp = templates["unpack_esp"]["script"]
    assert 'struct.unpack_from("<I", client.read_memory(base + pe_off, 0x54), 0x50)' in esp, \
        "unpack_esp: SizeOfImage must be read at e_lfanew + 0x50"


def test_auto_analyze_deep_elf_integration():
    """Integration: analyze_artifact mounts deep_analysis['elf'] for a min ELF."""
    import importlib.util
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    spec = importlib.util.spec_from_file_location(
        "auto_analyze", SCRIPTS_DIR / "auto_analyze.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    elf_bytes = (b"\x7fELF" + b"\x02\x01\x01\x00" + b"\x00" * 56
                 + b"\x03\x00" + b"\x00" * 100)
    with tempfile.TemporaryDirectory() as out_dir:
        with tempfile.NamedTemporaryFile(suffix=".elf", delete=False) as f:
            f.write(elf_bytes)
            tmp_path = f.name
        try:
            result = mod.analyze_artifact(tmp_path, out_dir, skip_yara=True)
            da = result["deep_analysis"]
            assert isinstance(da, dict)
            assert "elf" in da, "deep_analysis must contain 'elf' key"
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def test_auto_analyze_deep_text_no_crash():
    """Text file: deep branch stays empty dict, no crash."""
    import importlib.util
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    spec = importlib.util.spec_from_file_location(
        "auto_analyze", SCRIPTS_DIR / "auto_analyze.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    with tempfile.TemporaryDirectory() as out_dir:
        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as f:
            f.write(b"just some plain text, not a binary")
            tmp_path = f.name
        try:
            result = mod.analyze_artifact(tmp_path, out_dir, skip_yara=True)
            assert isinstance(result["deep_analysis"], dict)
            assert result["deep_analysis"] == {}
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def test_debugger_bridge_no_utcnow_deprecation():
    """Regression guard: no deprecated datetime.utcnow(); use timezone-aware now."""
    src = (SCRIPTS_DIR / "debugger_bridge.py").read_text(encoding="utf-8")
    assert "utcnow" not in src, "datetime.utcnow() is deprecated; use datetime.now(timezone.utc)"
    assert "datetime.now(timezone.utc)" in src, "expected timezone-aware now() usage"
    assert "from datetime import datetime, timezone" in src, \
        "import must include 'timezone' for timezone-aware timestamps"


def test_common_io_utils_truncation_and_error():
    """Cover truncation branch (allow_truncation=True) and FileTooLargeError (False)."""
    from common.io_utils import read_file, FileTooLargeError

    with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as f:
        f.write(b"A" * 200)
        tmp_path = f.name
    try:
        # a) default allow_truncation=True -> truncated head, no raise
        data = read_file(tmp_path, max_size=100)
        assert len(data) == 100, "should return truncated 100 bytes"

        # b) allow_truncation=False -> FileTooLargeError
        with pytest.raises(FileTooLargeError):
            read_file(tmp_path, max_size=100, allow_truncation=False)

        # c) max_size above actual size -> full content returned
        data = read_file(tmp_path, max_size=300)
        assert len(data) == 200, "should return full 200 bytes when under limit"
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


def test_parser_handles_file_too_large(monkeypatch):
    """Parser must fail cleanly (FileTooLargeError) on oversized input via monkeypatch."""
    import importlib.util
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))

    def _load(name, filename):
        spec = importlib.util.spec_from_file_location(name, SCRIPTS_DIR / filename)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    import common.io_utils as io_utils
    # read_file's positional default max_size is bound at def time; override it
    # via __defaults__ so an oversized file triggers FileTooLargeError.
    monkeypatch.setattr(io_utils.read_file, "__defaults__", (10,))

    with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as f:
        f.write(b"\x7fELF" + b"\x00" * 200)  # 207 bytes > 10
        tmp_path = f.name
    try:
        elf_mod = _load("elf_deep_scan", "elf_deep_scan.py")
        with pytest.raises(io_utils.FileTooLargeError):
            elf_mod.read_file(tmp_path, allow_truncation=False)
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


def test_auto_analyze_triage_integration():
    """Integration: analyze_artifact mounts triage indicators + next steps."""
    import importlib.util
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    spec = importlib.util.spec_from_file_location(
        "auto_analyze", SCRIPTS_DIR / "auto_analyze.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    sample = (b"download from http://evil.example.com beacon 8.8.8.8 "
              b"and run CreateProcess to spawn a shell")
    with tempfile.TemporaryDirectory() as out_dir:
        with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as f:
            f.write(sample)
            tmp_path = f.name
        try:
            result = mod.analyze_artifact(tmp_path, out_dir, skip_yara=True)
            tri = result["triage"]
            assert isinstance(tri, dict)
            inds = tri["triage_indicators"]
            assert "urls" in inds and "ipv4" in inds
            assert isinstance(tri["recommended_next_steps"], list)
            assert len(tri["recommended_next_steps"]) > 0
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def test_auto_analyze_triage_text_no_crash():
    """Plain text: triage branch runs and deep_analysis stays empty dict."""
    import importlib.util
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    spec = importlib.util.spec_from_file_location(
        "auto_analyze", SCRIPTS_DIR / "auto_analyze.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    with tempfile.TemporaryDirectory() as out_dir:
        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as f:
            f.write(b"just some plain text, not a binary")
            tmp_path = f.name
        try:
            result = mod.analyze_artifact(tmp_path, out_dir, skip_yara=True)
            assert result["deep_analysis"] == {}
            assert "triage" in result and isinstance(result["triage"], dict)
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def test_auto_analyze_triage_import_failure_isolated(monkeypatch):
    """If triage_artifact import fails, pipeline still returns a result."""
    import builtins
    import importlib.util
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    spec = importlib.util.spec_from_file_location(
        "auto_analyze", SCRIPTS_DIR / "auto_analyze.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    real_import = builtins.__import__
    def _fake_import(name, *a, **k):
        if name == "triage_artifact":
            raise ImportError("simulated missing module")
        return real_import(name, *a, **k)
    monkeypatch.setattr(builtins, "__import__", _fake_import)

    with tempfile.TemporaryDirectory() as out_dir:
        with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as f:
            f.write(b"http://x.example.com 1.2.3.4")
            tmp_path = f.name
        try:
            result = mod.analyze_artifact(tmp_path, out_dir, skip_yara=True)
            assert isinstance(result, dict)
            assert result["triage"].get("_error", "").startswith(
                "triage enrichment failed:")
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def test_auto_analyze_crypto_scan_integration():
    """Integration: analyze_artifact mounts crypto_scan with AES S-box sample."""
    import importlib.util
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    spec = importlib.util.spec_from_file_location(
        "auto_analyze", SCRIPTS_DIR / "auto_analyze.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    aes_sbox = bytes([0x63,0x7c,0x77,0x7b,0xf2,0x6b,0x6f,0xc5,0x30,0x01,0x67,0x2b,0xfe,0xd7,0xab,0x76,
                     0xca,0x82,0xc9,0x7d,0xfa,0x59,0x47,0xf0,0xad,0xd4,0xa2,0xaf,0x9c,0xa4,0x72,0xc0])
    sample = b"preamble" + aes_sbox + b"trailer_data_here"

    with tempfile.TemporaryDirectory() as out_dir:
        with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as f:
            f.write(sample)
            tmp_path = f.name
        try:
            result = mod.analyze_artifact(tmp_path, out_dir, skip_yara=True)
            cs = result["crypto_scan"]
            assert isinstance(cs, dict)
            assert "_error" not in cs, f"unexpected crypto scan error: {cs.get('_error')}"
            assert isinstance(cs["constants"], list)
            assert len(cs["constants"]) > 0, "AES S-box must be detected"
            algos = [c["algorithm"] for c in cs["constants"]]
            assert any("AES" in a for a in algos), f"expected AES in {algos}"
            # Legacy inline indicators must remain intact (non-regression)
            assert "crypto_indicators" in result
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def test_auto_analyze_crypto_scan_text_no_crash():
    """Plain text: crypto_scan returns empty lists, no crash."""
    import importlib.util
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    spec = importlib.util.spec_from_file_location(
        "auto_analyze", SCRIPTS_DIR / "auto_analyze.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    with tempfile.TemporaryDirectory() as out_dir:
        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as f:
            f.write(b"just some plain text, not a binary")
            tmp_path = f.name
        try:
            result = mod.analyze_artifact(tmp_path, out_dir, skip_yara=True)
            cs = result["crypto_scan"]
            assert isinstance(cs, dict)
            assert cs.get("constants", []) == []
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def test_auto_analyze_crypto_scan_import_failure_isolated(monkeypatch):
    """If find_crypto import fails, pipeline still returns a result."""
    import builtins
    import importlib.util
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    spec = importlib.util.spec_from_file_location(
        "auto_analyze", SCRIPTS_DIR / "auto_analyze.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    real_import = builtins.__import__
    def _fake_import(name, *a, **k):
        if name == "find_crypto":
            raise ImportError("simulated missing module")
        return real_import(name, *a, **k)
    monkeypatch.setattr(builtins, "__import__", _fake_import)

    with tempfile.TemporaryDirectory() as out_dir:
        with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as f:
            f.write(b"http://x.example.com 1.2.3.4")
            tmp_path = f.name
        try:
            result = mod.analyze_artifact(tmp_path, out_dir, skip_yara=True)
            assert isinstance(result, dict)
            assert result["crypto_scan"].get("_error", "").startswith(
                "crypto scan failed:")
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def test_auto_analyze_deep_pe_integration():
    """Integration: analyze_artifact mounts deep_analysis['pe'] for a min PE (MZ header)."""
    import importlib.util
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    spec = importlib.util.spec_from_file_location(
        "auto_analyze", SCRIPTS_DIR / "auto_analyze.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    # Minimal "MZ" file: analyze_pe returns a dict (possibly with "error"),
    # but it must still be mounted under deep_analysis["pe"].
    pe_bytes = b"MZ" + b"\x00" * 58 + b"\x3c\x00\x00\x00" + b"\x00" * 64
    with tempfile.TemporaryDirectory() as out_dir:
        with tempfile.NamedTemporaryFile(suffix=".exe", delete=False) as f:
            f.write(pe_bytes)
            tmp_path = f.name
        try:
            result = mod.analyze_artifact(tmp_path, out_dir, skip_yara=True)
            da = result["deep_analysis"]
            assert isinstance(da, dict)
            assert "pe" in da, "deep_analysis must contain 'pe' key"
            assert isinstance(da["pe"], dict)
            if "error" in da["pe"]:
                assert isinstance(da["pe"]["error"], str)
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def test_auto_analyze_deep_pe_import_failure_isolated(monkeypatch):
    """If pe_deep_scan import fails, pipeline still returns a result (no crash)."""
    import builtins
    import importlib.util
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    spec = importlib.util.spec_from_file_location(
        "auto_analyze", SCRIPTS_DIR / "auto_analyze.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    real_import = builtins.__import__
    def _fake_import(name, *a, **k):
        if name == "pe_deep_scan":
            raise ImportError("simulated missing module")
        return real_import(name, *a, **k)
    monkeypatch.setattr(builtins, "__import__", _fake_import)

    with tempfile.TemporaryDirectory() as out_dir:
        with tempfile.NamedTemporaryFile(suffix=".exe", delete=False) as f:
            f.write(b"MZ" + b"\x00" * 128)
            tmp_path = f.name
        try:
            result = mod.analyze_artifact(tmp_path, out_dir, skip_yara=True)
            assert isinstance(result, dict)
            assert result["deep_analysis"].get("_error", "").startswith(
                "deep analysis failed:")
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def test_auto_analyze_deep_apk_integration():
    """Integration: analyze_artifact mounts deep_analysis['apk'] for a min APK (valid zip)."""
    import importlib.util
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    spec = importlib.util.spec_from_file_location(
        "auto_analyze", SCRIPTS_DIR / "auto_analyze.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    import zipfile
    with tempfile.TemporaryDirectory() as out_dir:
        apk_path = os.path.join(out_dir, "sample.apk")
        with zipfile.ZipFile(apk_path, "w") as z:
            z.writestr("AndroidManifest.xml",
                       b'<manifest package="com.example.test" '
                       b'android:versionCode="1"></manifest>')
        result = mod.analyze_artifact(apk_path, out_dir, skip_yara=True)
        da = result["deep_analysis"]
        assert isinstance(da, dict)
        assert "apk" in da, "deep_analysis must contain 'apk' key"
        assert isinstance(da["apk"], dict)
        if "error" in da["apk"]:
            assert isinstance(da["apk"]["error"], str)


def test_auto_analyze_deep_apk_invalid_zip_no_crash():
    """Invalid APK (PK header but corrupt): analyze_apk returns error dict, still mounted."""
    import importlib.util
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    spec = importlib.util.spec_from_file_location(
        "auto_analyze", SCRIPTS_DIR / "auto_analyze.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    with tempfile.TemporaryDirectory() as out_dir:
        with tempfile.NamedTemporaryFile(suffix=".apk", delete=False) as f:
            f.write(b"PK\x03\x04" + b"\x00" * 100)
            tmp_path = f.name
        try:
            result = mod.analyze_artifact(tmp_path, out_dir, skip_yara=True)
            da = result["deep_analysis"]
            assert isinstance(da.get("apk"), dict), \
                "even invalid APK must mount a dict under deep_analysis['apk']"
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def test_auto_analyze_deep_apk_import_failure_isolated(monkeypatch):
    """If apk_deep_scan import fails, pipeline still returns a result (no crash)."""
    import builtins
    import importlib.util
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    spec = importlib.util.spec_from_file_location(
        "auto_analyze", SCRIPTS_DIR / "auto_analyze.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    real_import = builtins.__import__
    def _fake_import(name, *a, **k):
        if name == "apk_deep_scan":
            raise ImportError("simulated missing module")
        return real_import(name, *a, **k)
    monkeypatch.setattr(builtins, "__import__", _fake_import)

    with tempfile.TemporaryDirectory() as out_dir:
        with tempfile.NamedTemporaryFile(suffix=".apk", delete=False) as f:
            f.write(b"PK\x03\x04" + b"\x00" * 100)
            tmp_path = f.name
        try:
            result = mod.analyze_artifact(tmp_path, out_dir, skip_yara=True)
            assert isinstance(result, dict)
            assert result["deep_analysis"].get("_error", "").startswith(
                "deep analysis failed:")
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def test_risk_hint_signature_and_no_crash():
    """Module 5 source: risk_hint returns (rating, reasons); high-signal -> Medium, low -> Unknown/Low."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "report_from_triage", SCRIPTS_DIR / "report_from_triage.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    high = {
        "prefix_entropy": 7.9,
        "indicators": {
            "urls": ["http://x.example.com"],
            "ipv4": ["1.2.3.4"],
            "suspicious_terms": ["CreateProcess"],
        },
        "magic_hints": ["PE x64 (Windows executable)"],
    }
    rating, reasons = mod.risk_hint(high)
    assert isinstance(rating, str)
    assert isinstance(reasons, list)
    assert rating == "Medium", f"expected Medium, got {rating}"
    assert len(reasons) >= 3

    # Low-signal input must not crash and returns Unknown/Low.
    low_rating, low_reasons = mod.risk_hint({})
    assert low_rating == "Unknown/Low"
    assert "limited evidence from offline triage" in low_reasons


def test_auto_analyze_risk_hint_integration():
    """Module 5 integration: high-signal sample mounts normalized risk_hint."""
    import importlib.util
    import os as _os
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    spec = importlib.util.spec_from_file_location(
        "auto_analyze", SCRIPTS_DIR / "auto_analyze.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    sample = _os.urandom(4096) + (
        b" http://evil.example.com 8.8.8.8 CreateProcess beacon here")
    with tempfile.TemporaryDirectory() as out_dir:
        with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as f:
            f.write(sample)
            tmp_path = f.name
        try:
            result = mod.analyze_artifact(tmp_path, out_dir, skip_yara=True)
            rh = result["risk_hint"]
            assert isinstance(rh, dict)
            assert "_error" not in rh, f"unexpected risk hint error: {rh.get('_error')}"
            assert rh["rating"] == "medium", f"expected 'medium', got {rh.get('rating')}"
            assert isinstance(rh["reasons"], list)
            assert len(rh["reasons"]) >= 3
            # Verbatim original rating preserved for downstream tooling.
            assert rh["rating_raw"] == "Medium"
        finally:
            try:
                _os.unlink(tmp_path)
            except OSError:
                pass


def test_auto_analyze_risk_hint_text_no_crash():
    """Module 5 no-regression: plain text yields risk_hint without breaking schema."""
    import importlib.util
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    spec = importlib.util.spec_from_file_location(
        "auto_analyze", SCRIPTS_DIR / "auto_analyze.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    with tempfile.TemporaryDirectory() as out_dir:
        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as f:
            f.write(b"just some plain text, not a binary")
            tmp_path = f.name
        try:
            result = mod.analyze_artifact(tmp_path, out_dir, skip_yara=True)
            assert isinstance(result["risk_hint"], dict)
            # No regression: existing top-level keys remain present and untouched.
            for key in ("deep_analysis", "triage", "crypto_scan", "risk_indicators"):
                assert key in result, f"schema regression: missing '{key}'"
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def test_auto_analyze_risk_hint_import_failure_isolated(monkeypatch):
    """If report_from_triage import fails, pipeline still returns a result (no crash)."""
    import builtins
    import importlib.util
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    spec = importlib.util.spec_from_file_location(
        "auto_analyze", SCRIPTS_DIR / "auto_analyze.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    real_import = builtins.__import__
    def _fake_import(name, *a, **k):
        if name == "report_from_triage":
            raise ImportError("simulated missing module")
        return real_import(name, *a, **k)
    monkeypatch.setattr(builtins, "__import__", _fake_import)

    with tempfile.TemporaryDirectory() as out_dir:
        with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as f:
            f.write(b"http://x.example.com 1.2.3.4")
            tmp_path = f.name
        try:
            result = mod.analyze_artifact(tmp_path, out_dir, skip_yara=True)
            assert isinstance(result, dict)
            assert result["risk_hint"].get("_error", "").startswith(
                "risk hint failed:")
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def test_auto_analyze_yara_gen_integration():
    """Module 6: yara_gen generates the rule (not the inline fallback)."""
    import importlib.util
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    spec = importlib.util.spec_from_file_location(
        "auto_analyze", SCRIPTS_DIR / "auto_analyze.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    elf_bytes = (b"\x7fELF" + b"\x02\x01\x01\x00" + b"\x00" * 56
                 + b"\x03\x00" + b"\x00" * 100)
    with tempfile.TemporaryDirectory() as out_dir:
        with tempfile.NamedTemporaryFile(suffix=".elf", delete=False) as f:
            f.write(elf_bytes)
            tmp_path = f.name
        try:
            result = mod.analyze_artifact(tmp_path, out_dir, skip_yara=False)
            meta = result["yara_rule_meta"]
            assert meta["generator"] == "yara_gen", meta
            yara_file = os.path.join(out_dir, f"{Path(tmp_path).name}.yar")
            assert os.path.isfile(yara_file), "YARA rule file must be written"
            content = Path(yara_file).read_text(encoding="utf-8")
            assert "rule AutoGen_" in content
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def test_auto_analyze_yara_gen_text_no_crash():
    """Module 6 no-regression: plain text still yields a YARA rule, no crash."""
    import importlib.util
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    spec = importlib.util.spec_from_file_location(
        "auto_analyze", SCRIPTS_DIR / "auto_analyze.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    with tempfile.TemporaryDirectory() as out_dir:
        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as f:
            f.write(b"just some plain text, not a binary")
            tmp_path = f.name
        try:
            result = mod.analyze_artifact(tmp_path, out_dir, skip_yara=False)
            assert "yara_rule_meta" in result
            yara_file = os.path.join(out_dir, f"{Path(tmp_path).name}.yar")
            assert os.path.isfile(yara_file), "YARA rule file must still be written"
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def test_auto_analyze_yara_gen_import_failure_isolated(monkeypatch):
    """If yara_gen import fails, fall back to the inline generator."""
    import builtins
    import importlib.util
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    spec = importlib.util.spec_from_file_location(
        "auto_analyze", SCRIPTS_DIR / "auto_analyze.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    real_import = builtins.__import__
    def _fake_import(name, *a, **k):
        if name == "yara_gen":
            raise ImportError("simulated missing module")
        return real_import(name, *a, **k)
    monkeypatch.setattr(builtins, "__import__", _fake_import)

    with tempfile.TemporaryDirectory() as out_dir:
        with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as f:
            f.write(b"http://x.example.com 1.2.3.4")
            tmp_path = f.name
        try:
            result = mod.analyze_artifact(tmp_path, out_dir, skip_yara=False)
            assert result["yara_rule_meta"]["generator"] == "inline_fallback"
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def test_auto_analyze_ghidra_status_integration():
    """Module 7: cheap detect_ghidra() surfaced; subprocess logic stays standalone."""
    import importlib.util
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    spec = importlib.util.spec_from_file_location(
        "auto_analyze", SCRIPTS_DIR / "auto_analyze.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    with tempfile.TemporaryDirectory() as out_dir:
        with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as f:
            f.write(b"http://x.example.com 1.2.3.4")
            tmp_path = f.name
        try:
            result = mod.analyze_artifact(tmp_path, out_dir, skip_yara=True)
            gh = result["ghidra_status"]
            assert isinstance(gh, dict)
            assert "installed" in gh, "detect_ghidra result must carry 'installed'"
            assert isinstance(gh["installed"], bool)
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def test_auto_analyze_ghidra_import_failure_isolated(monkeypatch):
    """If ghidra_headless import fails, pipeline still returns a result (no crash)."""
    import builtins
    import importlib.util
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    spec = importlib.util.spec_from_file_location(
        "auto_analyze", SCRIPTS_DIR / "auto_analyze.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    real_import = builtins.__import__
    def _fake_import(name, *a, **k):
        if name == "ghidra_headless":
            raise ImportError("simulated missing module")
        return real_import(name, *a, **k)
    monkeypatch.setattr(builtins, "__import__", _fake_import)

    with tempfile.TemporaryDirectory() as out_dir:
        with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as f:
            f.write(b"http://x.example.com 1.2.3.4")
            tmp_path = f.name
        try:
            result = mod.analyze_artifact(tmp_path, out_dir, skip_yara=True)
            assert isinstance(result, dict)
            assert result["ghidra_status"].get("error", "").startswith(
                "ghidra detection failed:")
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def test_auto_analyze_rop_integration():
    """Module 8: ROP gadget summary mounted for an executable (ELF)."""
    import importlib.util
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    spec = importlib.util.spec_from_file_location(
        "auto_analyze", SCRIPTS_DIR / "auto_analyze.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    elf_bytes = (b"\x7fELF" + b"\x02\x01\x01\x00" + b"\x00" * 56
                 + b"\x03\x00" + b"\x00" * 100)
    with tempfile.TemporaryDirectory() as out_dir:
        with tempfile.NamedTemporaryFile(suffix=".elf", delete=False) as f:
            f.write(elf_bytes)
            tmp_path = f.name
        try:
            result = mod.analyze_artifact(tmp_path, out_dir, skip_yara=True)
            rg = result["rop_gadgets"]
            assert isinstance(rg, dict)
            assert "_error" not in rg, f"unexpected rop error: {rg.get('_error')}"
            assert isinstance(rg.get("total_gadgets"), int)
            assert isinstance(rg.get("categories"), dict)
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def test_auto_analyze_rop_text_no_crash():
    """Module 8: non-executable text yields empty rop_gadgets, no crash."""
    import importlib.util
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    spec = importlib.util.spec_from_file_location(
        "auto_analyze", SCRIPTS_DIR / "auto_analyze.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    with tempfile.TemporaryDirectory() as out_dir:
        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as f:
            f.write(b"just some plain text, not a binary")
            tmp_path = f.name
        try:
            result = mod.analyze_artifact(tmp_path, out_dir, skip_yara=True)
            assert result["rop_gadgets"] == {}
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def test_auto_analyze_rop_import_failure_isolated(monkeypatch):
    """If rop_finder import fails, pipeline still returns a result (no crash)."""
    import builtins
é®pVs÷pSO¹»;1šÎÀ„ÉFfÆ(‚“>fš‰ÎG¤ÆÔ­Ï…¦Â‘•–*1\_ÇŞ\'Kbğû˜#ôSj>:)ªƒt5UM2 à4é”¶RU‚²+¿—Ùo`ôŒ×dyuìP8ÎDı³àÍŞ85cáa<ïf­¢ÿ¤nİ£ä©(IÍ(k›$Kêvß6&«=*4¯.zí$u'zğ¶!ÊÓ	ø•„+m_¡ü±Ÿ±‚«Œ•ªğMeõRwv¾{ÎYÎ¹x-óÖdkèñ×äœtÜlÔÒ=e¨•íqÿ<]¬|@'•?5~kœ'´ğx^¾¾pRçÖ(ÔÍ)Z®j‹÷KÒ^ÓÍ'eÅz~&7é:›¦ªÂªJ2£ˆWâ,‡“²Ñdù‹ Wó+TVnõ5JùOz,— —x<‰Æœö\"ÏÓ0[jVİ‚ğ]i¥-v€û1(‚m0îÛ÷#şâä›à‡e(—.±¥I+wazû¸„¦A>G!æÿpöQ–­[¶h†m›¶mÛ¶mÛ¶mÛÌ°mÛÌ@†}sï:§Î{gWíºu[[­­5ÿ­Ùç˜ãë]`ªœ]d:£cWPáRW=»ÉÒ#`$Å‹³ÂšÉ{™QK˜-ÛÏ*±1Ìò}inÜúóU2ÿ•±¤åy¦Kd]SÇÃ*ÄÃÇ’³¨ë«mŒJ›¤1<á30ˆ°B~é-õŒT£Õ­®ÆÑ]§Œ @ü¿?œ2U‘ƒŸÚõİˆÇı{³"õÆ¶²—=f´/}×ÓèŸM<ëKKRúæùÅÆrÍ¬%ÄÎö‹î"¿êÁ0÷Ü¾MÛôù’µ&«JX–S.ªêĞzúO”×êc/Ï'3b¾°= NßˆÆğÇrAĞ»á&0Öæ±`q4WêëÁ0ÌQº—pãåö*;0Ë¡TSRG×,¤/ĞÙòû?¥’‰ÜèáˆØ³»ËN¨ıˆ¢IM‡\GÕ0òZãÊ
_2°Á˜Ÿ@]-Ê6.=HtĞ\K[‡ğàoŒ£EÇ¼!×²D|Z*Š_ò¾9%ŒíoìÈ`^œ(£§h{Û)ÈqF‹ ºÙ
È¯ğC¸&¼£{ëş[ Z¸$šö±ˆ¶æ„ áÜ	ã0—å¤àD¦I"Š	>fè yaƒê
› ‡_^3¥¬)ÄMÖL½ÏÃ”×Å*+Eêb¼1ßàWJ=9w'æ%h’ÑƒmMõåô;Ò+æãù@ÊZ¥ÌWóg€bˆaK`=Ú¢	÷D&æ’íöª˜Ï‘:>Wœ„Z×:#Œ?‹{®*d’–0÷êãÜ‹Kœ‡Òü°)üØŠŞ<›ÊÀÃ³±¿çÍÃÙ;UÖ¶(
¬eA·èB"âêŸ8úušÃH>ÔªJ“¤ğLHĞûìŒtûy®NY˜E=•eŒ¡¿zqw¿·“ÉI4¸(à×iD„s„ÜèòÖJ¶eTÖÎş“]Ã0èÚV/Èœ)1>†š(K¡Á â†Šú›ÿ„|àÎˆVBG¥[ºá–|?ñJËSìŠk3W…¢Í]èšåüìŞÇOmJÂ83å—b}„MŸúww~du„ÚÁxÊ!HP37ZÙ•8I*Ww†N‚råB|“ì¶±¯ëVKˆ¶CTî“;¬3ÂôîWuàÁa€äÊ7#—×uˆv•”çh>J|jYDrz­ß ¯qg32ô³pªqZhÕ®ßMÌ![Èõ2›Ù7N©À€iæÊÂWüâ3cõKªÏV>€|æZCí|ád”'ú^á	L
æöPG©b» oĞ‘Õ¡HtA™^·a¯¶©«'şé““úKv¥AØBokç=@é¹ÕêG‹XµÚ˜OR:sÅtÈXÉHCª¾NyÏV/sL.&pDÍ˜d(d–òÀKƒ!6£ğoí;€Èd¨Hô’Èñà†åi—ıš'a°OìnÜ³%&ó0ÉÓW4Gh-nıã¸Scá’6lÏÌ/£r&áì7í£¥„dÇí¨´ö¨´}h›:Db[´Ş80ô3’îG:FÒt‡ø£U©¼
CŠ
–’¹ËıDË}¤Ë¯SdğÔE	XÚ¯ZçzdÊè\ÄƒŞ
¹Şàãz6 ÀŒí6N=W"“Ó¦6³fµ0[“ğ\‡)åƒéS½‚,JCeNu[Äí¸‡wcƒorÄˆeğÚ°65@.5€–z¨í}Ew¾©:OÇs‰´{ ¤puÓĞÛZáW7hø©rR4úfÁ?Y˜›[ UöG‘Vk. V`ÈX;ì¦œì¦ˆC½Ê¡iíû„_“L_Ì	Àe@(ÄòŠeÚoé1Ü?n"‰Ğiqíª±T`)bì®õM2v
æDoÊ4Éú‚ c«ÇŠ›~bÂ}‡Ib±ª&U:nèÔ›ç—Ru)µ™XàJx¦a”E¥Mlï8~¤HßxÛÔq=‚o†]Ôà*É[6à8Ú¦‡§^Ú·?»j$G{nHT›İş^`•$»+Şœš‰‚d‚iì×Æ*h®Eçä=¡/%‡X"IL¾q/ı3ygDè[óq´/­ÑjWñ\¹Ã<Mbí³"ïMñıÌ ¯sõà9P½’KT¤È >¨Œ#‚€<4UrÔîÔt·ò9C*$æÀ\ø<Ñ¢GeFÁÁ/]”TN{BsÜ§NÛ4z*Â*Ağ‡H4ÔF‘Ò/_š/„bMƒ€Ä‚Ù’@ÉL…¥]ù™£›Â4±ĞwX2}®Á¥Ä"Ñ$H…÷»w¨¢6'Î<‰1äN6—L{€ô	@2ÁR§+ÛF× Àd~>»ëz•˜PŒ6Pç~·±Ú¬Él7QÓµÄº+ÊOO’ó¥´šì ÷u+ª¥ã¶Gİk¿ª‘V£îLi)‹¯¢hŒkB+ÉàÌ–åPäÇZÎ`‹ôˆZ>Ã¾ïîSaŠûˆñQH‹ù¡{„€N¿]•Hñus²ù½•“ıbM,İ"ì‰pvv¦=Îçš€Gi–ëJu†ùõŠ€KBuïÕyŒMZ!›Cİ•–©ÜQ?~{8W+o+e«%üêØî…ÁÔøN^µŸ,'ûºDÔ
&ü¢
BæşƒÅ ¶53ª¥´Ùâ²~vËöĞ•Is,6ÿ£x%fìÂMí¥’„'\$û½‘xLOU‹3˜}ãä~[:o=rËš8¶E-ı¡PÈ¦0—_,tcp};^ŠÀ¯fî´¼ŸCJ?î„k„šûõƒŸtäs*†%u,Ââ›à%>rú;”Í]ø‡mœkfÔàÅÕ£¤0š,ó-W$;sÚÜ#A`“ &ùy
¨&U¤t~¾Y4O ˜FîU3‹é)‰L_„ pÏ§-Äôz‡£úø¹İâ—˜‰j{‘¹ ÒªD:^3…@–¦Œ!zh/uUZO³ÂŠCóÿRòÃÚ."Y7®Ç:5WW6ë!q@¢~lVÕ~[bY_µrå\”SÒî\lanÎ"‹©…<"qğ÷6,úÑJÊáPX4åÍÕTÇ‚ˆY1cÖ8;ªÔ\‹ÈØ÷ÈtökeÌØhiñ%gÈ|İQ­˜;öa½µNİ z=r5ßëc]rµ²+ª²IÕ^ÎÆÕâŠp?n`TPIï=NÉÿêg¥Pû‹¤Ì¼2À°òõ£|€•l]ïaõ4õ‘Ôá#qoò.®²qUÊ;KÒñ•Äø.›<‡ÌcJ&ŒK*?lâ¹şüGà1İÁÒÚkîXrw8ÅOêÉ¥Ï€—õ»G¸ÔXŸ—ÎÌ>Röó·òÊİ^áÏ¤·haÌ“Yî
xM»Õ‘Dú`n6t“i òÇúF`‚ç6·éñ7ríÒÅ\ğ¡äH>
9WCBÜ@Å$&gêlÊ3.cıÚÁ¸ò7Vß¡xo¿JeøOŒi•(‚dû?Ó‘ê¹æÙVSM¨`e1ÍìZh@¸l%zëêiÙûÇ6ŠMç›âëdI.ãŠÑô³t¢¼)Æ'—&êør¯ú»GûºÁyKâêgW2,Â·ÄôiÑ|9d†
£?˜Pš«ÍãùÛ½ücCÜ»%“R³‚uåÌC{vØ/3dÏC4Å1E5)tÓW¯o<…/Ëœˆ‘‰UõNèŒ«ô“k<À†…GC¿ƒÖQ	`[ã^˜.dœô–æJzÔ¼¼ªHÍ‚ŸU“ÍmÈ•hMOeôìŞÔJpßÈÙwÉ²¿@Ğ^-æVYí–ıb¨EOİÔ%vø¦‚}t0¼ VÇ ¢Hòø*ª†F¤¹sb06ü>§e¢ø$[“|IÁqhÔËoX9Ì¥¿ m?„¢yµ·Ä¨õA2_•©-’õ]¢å™q[‰ò#jûh ôè‘ı{ı'n@`P?
¿9Ê÷‚†ˆßv h^I‹÷C…‡œ-rE¦Ãª‹h\h*â÷ıVò‰qFæp*ŸÇ+ à¼ğ0"W§—ãİÌAüÙÔ9ºß«}nÕˆşÄf»D~Í.1'=Wp§ÇÑ^ûUœ“Î‘5º7ÕÜƒïmİ˜L<²Ã'¨!QÉË:~¶Caï;´ƒ\}$Ş™Wa,`ÛVĞ¹A’ Ù°˜‚¾½ƒ2©D#µhwµ ¾ÿ…¯‚#ı0#V¿±ìçK$èÊ´Ë;xü¤u‘Êùç§ò!ù5¸ìî]`­ä×¸B{oCêVÆ¥)ğÆR¸‰á9¶®°`Şà¬veg,¡beê8bœëËg1jW,j2®êÙû9İÚ×òxiLMí(ÍjK ´~¼^q»3Mf\ü$ø€¥”H7=ˆ~a˜JázZÈ0Sj¨ç†ÑÏV1ŒË.nà§ù³™çÖş
ä äJÅU€™ó÷½j»ûAšù	Y7c³ÇƒœçúÎIU¾ªªã\nÌsµ:—{Ä¤ı‚Ñr’Zû}î7Xšq†BôÛfCF…Ñns1é"ĞÑ°ª‡öª¸âAÌó‡L¥JrgR1Àx ¯$‰e.|¼}j7bˆQ³:1R†¼€Ã ÀÑ±…‹m€ÊÃÉ4IK°ã`ÆÍ	j$È O5€®¦$“ñÄ¤Æ ©ÂdF+NI·JÖÖî,°}tW!Â9ômhHÑ4é)ìjã79ı
$'EÃãÉjÛªj:*¤Ì0‘…W …êÇ7î^Ñ#*±
±…9EëäU\çÀ`ÀO¡ÀO#Ä7¹ğP¾¦eL>1ìÃ´u«ÏßeX}8úÌíZfw­òù­ı=kÉ€Ìä^|éÙcM³°•º¢‘¬	™ÂˆV9I›!¦sŠ¥ÁÙN4Y–œÅ]Úwó¬Boôe"çÛOÆWc½fØ¤îãÆ=ÓÈ{f„İIôƒIÃHbß¤Œ³ı§A—Ç’VÙ94Èbc¶]òò±-p§	f6NÅæ}!÷äš‘¬4˜ÂRÊrì*²¬×•š÷Ô$Aëõ+ªI‹ÇÅ‹¥•ñbš½à±Dó:Š”Ø;‰+úáq…ó!¯Q“w€ØbåŸœËÏ+½GA¤GÌjÑ$ìQ¹Š4pPfkÓ¤½ÀNy	'za+Èõ_ôJ ¸ 6gŸˆm'meÉÜµÓM‰åĞ†ßShÕÅ—³’@yXÚæiiûxäâñ„µ˜±Ò1Í9RJ°©qÕî¦+Êk"Ğ4É!Õi<zÊ`óÜ&Ü0ô6j§öyú@Ä¨Ş¸ûDcÏØÒmßiJ=şğ‡œ¹¦Û¸óœ|zäò%†ò
¤º‘nrÛNàÔ75äJ¶Íz™eALSš#yŸ—DğiÖ…S?–üU™]>ÙwÖ¦æÑv[–h®,d¶Š×ÊKì»êVœ¡şYL<O(zHÁ>™
Êğ5šJî.ºĞœ´š“Z²X²òÌÁù’¬qÈ®tLN¡.d—É‰OˆO%L¬zişY¾•øùk§9Ğ×ªR§;â¸^_¥!kÀuíÂC˜Œ*±›îÄ34¾t	mª)6ìØü&CåBNŸÆ1ø§„è…½”„¿glåd·Âg,èy<rMà¸¾’x5å¡a¿•÷äö!ãáİK)ÜØLÅcãi\mfÃ'‹j?VœeM?ğtĞ¤àZPù±†RÆ…ßÖÈ!Z9P=½<@5fHpøK¢P~»=¯èş==œ"›Œ÷]ıĞì>¢`ŒÆ,ªÆ2"?r`R<©v±´}VÑèŞ$‡X_vÙù™ÒŒƒ<k’®üÔ‰.åM1ÿg]ÏPLø;%Ê lÛ0ô²šÖúVôK2€£M4ën²>“m©ŞÏV¡Ş‰ø&| •ï3¸B‚oÒöÏƒcpY™7§rH¬3şÆ9‘Tw\ÈšrF6ÂíÂÑk! &œ*ôL³$œË™Ùl3›ä®N°üÔ±híJ¯8ñÃ<°‘EášB2˜,Xo¨¢šY^>PÅŒ.<=Âãò©†µÃ:ßî¼£]>iJ"\ã¾hİš¤ÆÈ#Œ‘'Ö­Rªñ¦„£FæJô'­,[×ïåZšK©e¬.HZà7¦EÃ×$!7D©.FY1§ ê2r˜3Ñ
İ4¦"qZ’ÛVU®ë¬ÃZP`7Ö±[šÙ­,zYB­­ë«'§Zå«î[EQšßlaQÈèÂKçË©Áfã¯h„K^èÓR“¯\Ajê€.ı +_Ë%~½ø‚“å%ÍÒ4Æ²ZÍ	[Ï[ˆRuŞl±8Yç"@¨eZ@s6*ı*<;4Ò J*³…IóÂ5”üEÿ}Ì +›`‘çğš2NTóG@Ö\2ñ‚¬^–;Jzÿ#oxú1³š‘NäÑ±³äJ"—-ßâ;ÓØ=…«m¿Ì‰ŸÏ®á1¿è°±RÆ:M™ÙD¼eRÔˆ~ ÑÁö£6	LÀškúÁ*¢.—TF×Lü-OMPêA^šˆ¾ÜÇè…6rb¯d"`.…ò„ê‚Bv]úAºuĞaíCØ®Á¦´•d=`ŠA;]x0@¤ºNMLrÂû±SÀêšZ\’U2öüÊí¨Œ—B¢À#vè…³ -©dG`›)ù²öà­à =ƒÖîbú“A°;úœ¾3¯¬VÒÆä[ı W ÷1Ğª-Ïé!–q’Ãu{Éa[¨[ŒÃ&qå:ûtş¡ßÀ-Ğ4k	ìYg‹RUy’šfÕT@ìL^„µ¦†’edàùlãóˆ¬ŞF‰ájÎ»N0Ğjúp6¾«‹<©P6À`lş›Ûúõö¤hœ5ODğ1}j:u3Ñµò‰ñCvÒ¾£Ëw‚L£Äáˆ*SôRğµÄ ËçPá”NäaöhºõiÒK|¼eƒÓkĞ“N’× é˜œ3p„x'
äì5
 Ûõ\lK°W!‰äxeèİw¸P±<n¢EJNÕJ‰‰iòï3€]™÷q>ĞŞ¡ñÀˆç5¼?5cÅÃıÔAsÙ³X³·`±!ëŒ‹†r)=“.œ˜Ë¼r­%·zâ)„«ªôeèömU_Ñˆ…f
Û5BØÀöM}osfÍİ=şôíV´÷`–ğ;ü¿&¢Sc–”RB‹l§â°¯Hûúïï(Üœî¯S¯ä•“„O`1ôá´%­Ú±=5Ï•FÌó}Ji1úbğat©S}óÆ÷U #K¸Ì:¼oßvEÿ÷« ú66¶Nú,¥ÓòÿçÏW‘åwõqmYìŸÌ2•‡ÉıC6ö#kğ‡“÷WQÕâ!¢å™hLÔà>ôÉ{’’¨	Œ´lŸ¸¸¼‰Q`XIIX3®¸¸‰˜1€\!]ÇIÖà¾AÃôîäıÁ„yÂ<HG)–u1Bp¤œ=)KÎ<r­¾—bá±r›tv>Ãg„ü©(è_À“zFğ|O,XD@D@H@àuuß¼§zèêêüÍ]@aé¦ÆzA”F`”†{ŒnÔ½ş\s¹şEê±ö"KHÉöÙ?ˆÚşµó/)H,ë]ğÜ×z-ÄJCÆ/Ít*¢§k?H/˜éÄÑq£ÚÎ`¿7ü5ä«Õ\&/¶¹¹³ù–½¾[júSM†0†]ñXZİ®îT/\ŸĞ.yä£¤P6bø ˆS_L¹œ	­cìc6ºçÇÑu-E´kÈ`)—¶Éè¡%ë{
š7Íúc5×M53†²ûCÔ
×^Np6”êÒK°ì¸’tËhX"Î–§”®'ÀÀ0*š€E¹´ıW%wBÅÀC¾‚B2zVğë|_:äW¡·üÅÚäŒ,¶?†üÄÒ»‘ Ûß{—Û¡•'¸MJ¿†l1u¢÷•‘›+6 ß|ÕÓ¾p[¡TŠøÂãËïÎ²µ‚‡ çT••ˆ‘'¢æ3Ê«ù{Ö1*%ªl³—gÉè&úı,¡“†xRŒ™?C^fÅExÙ(,®véÖ“3éˆjfXµê	›ÛYTŒpcÁ/ĞOcïd|ƒøÃÈş°( ¾¿|ú·;2ÿ÷FVr·3–6wümhC³;Í‘­¨)‹Äü’²½
˜’©’$Ì¿¡ ¦´ mfP.kr
[gÄ¹aU*òDò‰(Œ(}?†öè;äf²nG‚„÷8ÉnÚ}—½1=³£ÛĞ¹a¯%î¿g¨øšµ¼¯¸‚4jÎœ+€LL5i&eÈÃÒÎ}¥*´zøâ`œîÏm,FÒß¦„rÅ*lû1böU{½öm¿™AĞÙ1°c7râ01TB[1®dÁi‡†‘É¯ØqÑéÜÇJU9›¨	¶uWTzÅÈÖŞs—;©Š^ é/ÙT™ƒ<“ÑƒPs³CY±Y2jÃYh±aI·É><T¬ºX{·+·Ô\ã©ºôSÔ¶² &[éÔÆW¥p€´nC29ĞDå»l*İC,•c†Ÿ~Uâ‰şÂ6‚zà@]a%?º‚‹ïŠÊàÁ:ê&K"	Æº¨÷ÚOê5Ôc{ÁÈLh"—£:ªU&b–Ÿœ¶{¨$N P‚è-tòÏ¼H…_ûd—ÂŠµ$1Ú"ô:µPg“ÇUÏI•Ü¡C°ïwÑ8˜ÃéÏA4çİš$gôEg ÂqÂ¼ §ÅĞ	KÏy¢ü"²øfÂl²¿ Õ¯GcfÙuŸ!Ï¿q§ò0¾NŠ‘Ï§†'®ŠîëŸÄUŞÇ}åÁx¬Ú‹NĞf’ Û¥ÇæêşµJ­u€¨Ç¤Æ˜QSzO e³²7[~í•ÿê&†Ë8İ@Ğ¤áÇB ˆ¤ğÆ¨ë
ÓcñëOªb«­Réßëö·g9şÇ¬.dkèlmlãdlôO‰æ	 zøá%Ë¦Ïµó©@%îûS\n7³à€«fÈ}şyg2rsBë–YÕ»] g¹ı*°§†y>ÁîÖô±•§R?Ë,1!DípCÿé@Z4-LIÀ¹^´£,­¼ÖÊtsÿ…N}“gcTSƒ
ûYpè×)€h®(Hš?Kê?‘ö;†£{İõEÖ)­%}~ô àxZF0c}¦UÌ}ÈíV­ÜHøM˜x›•[ÈUï„ç“‰/H}·H*®=wŸ4öÄ:F<]bI—Gød\Â[Fƒ7»İhÖXıäŞXİ[=Ğ³O}à {c+›Gï'ˆñù3åçœB›?ş†«óoSş_D¯ÿPa+ã?ğü#ü#Ñ'¾),ÈıFtv6+¡vf¼ºm°5^-@Å xwqB¯a i‘¼ºvé_ÃdpnîÖ6wàÄn“Û(‹ƒC‚¡±ÇËóñr­‘ôd#6V÷›V@¦_Ä…ødï¬Â@4qL~¯‰Ê®[¨){?2ºÁ4DQ:+HHz+°Hš°¿ü±µ?ıñ^¶ÄQºkp£ôïşØËuy|ÎP%MÍW]7$:m,{ÁúÕ{Ìlú*0¼Vmµ9oî ÙÂÊğ=†­V¯bTè‘ òüª}4ìWû
}Íâj.}u*)ÑCö Ñ
c.0­f©*.)‹¨Qı?ì»=VëçS$ÅFi<^"’ÎŠ¤ÀX9!Có®J×ß¢é4ŸÙR O¹2óS/æ<+•¡ù”·×Ÿ¯hÛ6KàJ›4äR´¥™K2ó·¥Ì\‘¸æ*Wº-×âÚ“Õbz`ñÄ~Ä'VäBöçÑWïöê¦P™¤š»¨óuJ²õiœ2g8#OÜø¥U(lgè;5Ë,ì‹—.W©¾·ûU.nˆÈŞİ#ËÜèz0wæ5b¾ë#“ìÙ!¤*°Åô!‡¬­A7bè3›DM±eBgRebƒ½xcİ“ªT4ÇEl¤šÛötu\©b6ùCı”¦Têššzï‹i<6%9SÁ.¤LÏ8;‘ Ø—tÜ#B%ŠÆMO‹N3<ÚäÔà,µÃ„$+'Ö”Û.< 4°'gd¡‰@æo”ww³mòæ;Q-ÃŞ¹Õ|gß‘AÒ;p6b 6¸Ô¸Œ·Üù0ì™Ğâ¨M«„ML&ÃXçİáå§~2¯·£&.«Pp?O*ĞŒÈiCîR8Í@ö,:ER¸L6ÈíFjÕ­ ’ßå/‡=ãŒÿP€9…(‡•t’•pVº~•âX. TPÑ<uÏ¦vâ<rƒê’Q·ÔUD¥¾tçhDuã›ö( æH*œFMrí‰9¤rMe•@Ï“¤ƒMÕğ‚½J<AÀİ§_®I¿Å”ş‘ïã"ô‘ÙÏ<vö'%.İ{%Ğ·oŸ«jÄ÷?…¡¸¡­µ•±“ñ¿Êó¿•ää–äyj¨ê#‹.9*ëâñ!
á0i	p8dK/ìñ¢šµiOúWÚwò1q¦ÛµgÅw„ıµŸ-ôÏu¦ÓG™¶Ó/&'+¹¶¼ßåêĞ¶ĞÔº.Áèíg`FËÔbAV6Uoøú ûK†2è¨§âj)f0VaÔÖâR¦Šµ:ˆú§-NÎÎ®s¡´$YüáxZ€’·\ß¹iOµX ³5UÂ	4–06bÄô¼WÏPrr:‹©÷ÑQ:Ì Í¯oIê‰=•¬a„X˜Ë×4¡#Ó»I^o%™Cöì…¬nµ¥#¸KİÉ&|Ê<ßE²•v‹@†|V}*Õ¡-ßªG;æ¬ÎúQ·¦u½Ê"SXî…%'