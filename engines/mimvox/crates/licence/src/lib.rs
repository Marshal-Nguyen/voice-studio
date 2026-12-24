#[cfg(all(feature = "licence-dev", not(debug_assertions)))]
compile_error!("licence-dev trusts a key whose seed is public: a release build must not have it");

#[cfg(feature = "client")]
mod client;
mod doc;
mod store;

#[cfg(feature = "client")]
pub use client::*;
pub use doc::*;
pub use ed25519_dalek::{SigningKey, VerifyingKey};
pub use store::*;
