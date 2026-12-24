import Foundation
import StoreKit

private let product = "com.hevlich.mimvox.commercial"

// The numbers of Rust's `entitlement` and `bought`.
private enum Owns: Int32 { case no = 0, yes = 1, revoked = 2 }
private enum Bought: Int32 { case done = 0, cancelled = 1, pending = 2, failed = 3 }

typealias Changed = @convention(c) @Sendable (Int32, UnsafePointer<CChar>, UnsafePointer<CChar>) -> Void
typealias Answered = @convention(c) @Sendable (UInt, Int32, UnsafePointer<CChar>) -> Void

/// Only what Apple signed counts; a refund leaves the purchase here with its date.
private func entitlement() async -> (Owns, String, String) {
    for await result in Transaction.currentEntitlements {
        if case .verified(let bought) = result, bought.productID == product, bought.revocationDate == nil {
            return (.yes, String(bought.originalID), result.jwsRepresentation)
        }
    }
    if case .verified(let last) = await Transaction.latest(for: product), last.revocationDate != nil {
        return (.revoked, "", "")
    }
    return (.no, "", "")
}

/// Reads overlap (the start, a purchase, a restore): one that began before the last told answer is out of date.
private actor Teller {
    static let shared = Teller()
    private var begun = 0
    private var told = 0

    func begin() -> Int {
        begun += 1
        return begun
    }

    func tell(_ changed: Changed, _ turn: Int, _ said: (Owns, String, String)) {
        guard turn > told else { return }
        told = turn
        changed(said.0.rawValue, said.1, said.2)
    }
}

private func tell(_ changed: Changed) async {
    let turn = await Teller.shared.begin()
    await Teller.shared.tell(changed, turn, await entitlement())
}

/// What Apple just sold or changed, without asking again: its list of purchases may not have it yet.
private func tell(_ changed: Changed, _ result: VerificationResult<Transaction>) async {
    guard case .verified(let bought) = result, bought.productID == product else { return await tell(changed) }
    let turn = await Teller.shared.begin()
    let owned = bought.revocationDate == nil
    let said = owned ? (Owns.yes, String(bought.originalID), result.jwsRepresentation) : (Owns.revoked, "", "")
    await Teller.shared.tell(changed, turn, said)
}

@_cdecl("mimvox_store_watch")
func watch(_ changed: @escaping Changed) {
    Task.detached {
        await tell(changed)
        for await update in Transaction.updates {
            if case .verified(let transaction) = update {
                await transaction.finish()
            }
            await tell(changed, update)
        }
    }
}

@_cdecl("mimvox_store_price")
func price(_ id: UInt, _ answered: @escaping Answered) {
    Task.detached {
        do {
            if let found = try await Product.products(for: [product]).first {
                answered(id, 0, found.displayPrice)
            } else {
                answered(id, 1, "the App Store does not know the product")
            }
        } catch {
            answered(id, 1, "\(error)")
        }
    }
}

@_cdecl("mimvox_store_buy")
func buy(_ id: UInt, _ changed: @escaping Changed, _ answered: @escaping Answered) {
    Task { @MainActor in
        do {
            guard let found = try await Product.products(for: [product]).first else {
                return answered(id, Bought.failed.rawValue, "the App Store does not know the product")
            }
            switch try await found.purchase() {
            case .success(let result):
                switch result {
                case .verified(let transaction):
                    await tell(changed, result)
                    await transaction.finish()
                    answered(id, Bought.done.rawValue, "")
                case .unverified(_, let error):
                    answered(id, Bought.failed.rawValue, "\(error)")
                }
            case .pending:
                answered(id, Bought.pending.rawValue, "")
            case .userCancelled:
                answered(id, Bought.cancelled.rawValue, "")
            @unknown default:
                answered(id, Bought.failed.rawValue, "an answer this version does not know")
            }
        } catch StoreKitError.userCancelled {
            answered(id, Bought.cancelled.rawValue, "")
        } catch {
            answered(id, Bought.failed.rawValue, "\(error)")
        }
    }
}

/// Asks for the Apple Account's password, so only when the user presses Restore.
@_cdecl("mimvox_store_restore")
func restore(_ id: UInt, _ changed: @escaping Changed, _ answered: @escaping Answered) {
    Task { @MainActor in
        do {
            try await AppStore.sync()
            await tell(changed)
            answered(id, 0, "")
        } catch StoreKitError.userCancelled {
            answered(id, 2, "")
        } catch {
            answered(id, 1, "\(error)")
        }
    }
}
