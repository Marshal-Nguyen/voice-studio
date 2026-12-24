use std::path::PathBuf;
use std::process::Command;

fn main() {
    println!("cargo:rerun-if-changed=build.rs");
    println!("cargo:rerun-if-changed=Sources/store.swift");
    let macos = std::env::var("CARGO_CFG_TARGET_OS").as_deref() == Ok("macos");
    if !macos || std::env::var_os("CARGO_FEATURE_APPSTORE").is_none() {
        return;
    }
    let out = PathBuf::from(std::env::var_os("OUT_DIR").unwrap());
    let library = out.join("libmimvox_store.a");
    let home = std::env::var("HOME").unwrap_or_default();
    let status = Command::new("xcrun")
        .args(["swiftc", "-emit-library", "-static", "-O", "-parse-as-library", "-swift-version", "6"])
        .args(["-module-name", "MimvoxStore", "-target", "arm64-apple-macos14.0"])
        .args(["-file-prefix-map", &format!("{home}=~")])
        .arg("Sources/store.swift")
        .arg("-o")
        .arg(&library)
        .status()
        .expect("xcrun swiftc needs Xcode");
    assert!(status.success(), "compiling Sources/store.swift failed");
    println!("cargo:rustc-link-search=native={}", out.display());
    println!("cargo:rustc-link-lib=static=mimvox_store");
    println!("cargo:rustc-link-lib=framework=StoreKit");
    for (tool, below) in [("--show-sdk-path", "usr/lib/swift"), ("--find", "../../lib/swift/macosx")] {
        let mut command = Command::new("xcrun");
        command.args(["--sdk", "macosx", tool]);
        if tool == "--find" {
            command.arg("swiftc");
        }
        let said = command.output().expect("xcrun").stdout;
        let path = PathBuf::from(String::from_utf8(said).unwrap().trim());
        println!("cargo:rustc-link-search=native={}", path.join(below).display());
    }
}
