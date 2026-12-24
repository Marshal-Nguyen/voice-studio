#[cfg(all(feature = "appstore", feature = "self-update"))]
compile_error!("the App Store build cannot update itself: build it with `--no-default-features --features appstore`");
#[cfg(all(feature = "appstore", feature = "licence-dev"))]
compile_error!("`licence-dev` is not allowed in the App Store build");
#[cfg(feature = "appstore")]
const _: () = assert!(!mimvox_licence::PUBLIC_KEYS.is_empty(), "without a key no licence number is ever accepted");

pub const APP_STORE: bool = cfg!(feature = "appstore");
