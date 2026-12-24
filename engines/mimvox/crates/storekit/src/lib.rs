//! The commercial licence as an in-app purchase. Every callback comes on a thread of Apple's.

pub const PRODUCT: &str = "com.hevlich.mimvox.commercial";

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Entitlement {
    /// `transaction` is the purchase as Apple signed it (a JWS).
    Owned {
        original_id: String,
        transaction: String,
    },
    NotOwned,
    /// Bought once and refunded.
    Revoked,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Bought {
    Done,
    Cancelled,
    /// Somebody else has to approve it (Ask to Buy).
    Pending,
    Failed(String),
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Restored {
    /// What was found went to `watch` first.
    Done,
    Cancelled,
    Failed(String),
}

pub type Changed = Box<dyn Fn(Entitlement) + Send + Sync>;
pub type Then<T> = Box<dyn FnOnce(T) + Send>;

pub trait Shop: Send + Sync {
    /// Tells what is owned now, without the internet too, then every change. Call it once.
    fn watch(&self, changed: Changed);
    /// The price as Apple writes it in the buyer's shop.
    fn price(&self, then: Then<Result<String, String>>);
    /// A finished purchase reaches `watch` before `then`.
    fn buy(&self, then: Then<Bought>);
    fn restore(&self, then: Then<Restored>);
}

#[cfg(all(feature = "appstore", target_os = "macos"))]
pub use apple::AppStore;

#[cfg(all(feature = "appstore", target_os = "macos"))]
mod apple {
    use super::{Bought, Changed, Entitlement, Restored, Shop, Then};
    use std::collections::HashMap;
    use std::ffi::{CStr, c_char};
    use std::sync::{Mutex, OnceLock};

    type OnChange = extern "C" fn(i32, *const c_char, *const c_char);
    type OnAnswer = extern "C" fn(usize, i32, *const c_char);

    unsafe extern "C" {
        fn mimvox_store_watch(changed: OnChange);
        fn mimvox_store_price(id: usize, answered: OnAnswer);
        fn mimvox_store_buy(id: usize, changed: OnChange, answered: OnAnswer);
        fn mimvox_store_restore(id: usize, changed: OnChange, answered: OnAnswer);
    }

    static CHANGED: OnceLock<Changed> = OnceLock::new();
    type Waiting = (usize, HashMap<usize, Then<(i32, String)>>);
    static WAITING: Mutex<Option<Waiting>> = Mutex::new(None);

    /// The text is Swift's and ends with the call.
    fn text(said: *const c_char) -> String {
        if said.is_null() {
            return String::new();
        }
        unsafe { CStr::from_ptr(said) }.to_string_lossy().into_owned()
    }

    extern "C" fn changed(owns: i32, original_id: *const c_char, transaction: *const c_char) {
        let Some(tell) = CHANGED.get() else { return };
        tell(match owns {
            1 => Entitlement::Owned { original_id: text(original_id), transaction: text(transaction) },
            2 => Entitlement::Revoked,
            _ => Entitlement::NotOwned,
        });
    }

    extern "C" fn answered(id: usize, code: i32, said: *const c_char) {
        let mut waiting = WAITING.lock().unwrap_or_else(|e| e.into_inner());
        let then = waiting.as_mut().and_then(|(_, waiting)| waiting.remove(&id));
        drop(waiting);
        if let Some(then) = then {
            then((code, text(said)));
        }
    }

    fn wait(then: Then<(i32, String)>) -> usize {
        let mut waiting = WAITING.lock().unwrap_or_else(|e| e.into_inner());
        let (last, all) = waiting.get_or_insert_default();
        *last += 1;
        all.insert(*last, then);
        *last
    }

    pub struct AppStore;

    impl Shop for AppStore {
        fn watch(&self, tell: Changed) {
            if CHANGED.set(tell).is_ok() {
                unsafe { mimvox_store_watch(changed) };
            }
        }

        fn price(&self, then: Then<Result<String, String>>) {
            let id = wait(Box::new(|(code, said)| then(if code == 0 { Ok(said) } else { Err(said) })));
            unsafe { mimvox_store_price(id, answered) };
        }

        fn buy(&self, then: Then<Bought>) {
            let id = wait(Box::new(|(code, said)| {
                then(match code {
                    0 => Bought::Done,
                    1 => Bought::Cancelled,
                    2 => Bought::Pending,
                    _ => Bought::Failed(said),
                });
            }));
            unsafe { mimvox_store_buy(id, changed, answered) };
        }

        fn restore(&self, then: Then<Restored>) {
            let id = wait(Box::new(|(code, said)| {
                then(match code {
                    0 => Restored::Done,
                    2 => Restored::Cancelled,
                    _ => Restored::Failed(said),
                });
            }));
            unsafe { mimvox_store_restore(id, changed, answered) };
        }
    }
}

#[cfg(all(test, feature = "appstore", target_os = "macos"))]
mod tests {
    use super::*;

    /// A test program is not from the App Store: it owns nothing, and the shop does not know the product.
    #[test]
    fn the_shop_answers() {
        let (sender, answers) = std::sync::mpsc::channel();
        let told = sender.clone();
        AppStore.watch(Box::new(move |owns| drop(told.send(format!("{owns:?}")))));
        let wait = std::time::Duration::from_secs(60);
        assert_eq!(answers.recv_timeout(wait).unwrap(), "NotOwned");
        AppStore.price(Box::new(move |price| drop(sender.send(price.is_err().to_string()))));
        assert_eq!(answers.recv_timeout(wait).unwrap(), "true");
    }
}
