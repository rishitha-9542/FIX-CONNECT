/**
 * FixConnect Customer Loyalty Coins, Referrals & Vouchers Controller
 */
(function () {
    'use strict';

    function resolveApiBaseUrl() {
        if (typeof window === 'undefined') return 'http://127.0.0.1:5000/api';
        const origin = window.location.origin;
        if (!origin || origin === 'null' || window.location.protocol === 'file:') {
            return 'http://127.0.0.1:5000/api';
        }
        return `${origin}/api`;
    }

    function escapeHtml(value) {
        return String(value ?? '')
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

    function authHeaders() {
        const token = typeof sessionStorage !== 'undefined'
            ? sessionStorage.getItem('fixconnect_access_token')
            : null;
        return {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
        };
    }

    class LoyaltyRewardsController {
        constructor() {
            this.currentWallet = null;
        }

        showAlert(message, type = 'info') {
            const box = document.getElementById('loyaltyAlert');
            if (!box) return;
            box.className = `alert alert-${type} mb-3`;
            box.textContent = message;
            box.style.display = 'block';
        }

        async apiFetch(path, options = {}) {
            const resp = await fetch(`${resolveApiBaseUrl()}${path}`, {
                ...options,
                headers: { ...authHeaders(), ...(options.headers || {}) },
            });
            const json = await resp.json().catch(() => ({}));
            if (!resp.ok || json.success === false) {
                throw new Error(json.message || `HTTP ${resp.status}`);
            }
            return json.data;
        }

        renderWallet(wallet) {
            this.currentWallet = wallet;
            const progress = wallet.tier_progress || {};
            document.getElementById('kpiCoinBalance').textContent = `${wallet.coin_balance ?? 0} Coins`;
            document.getElementById('kpiCoinValue').textContent = `Worth Rs ${Number(wallet.coin_balance_inr || 0).toFixed(2)} (1 Coin = Rs ${Number(wallet.coin_value_inr || 1).toFixed(2)})`;
            document.getElementById('kpiTierBadge').textContent = wallet.tier || 'BRONZE';
            document.getElementById('kpiTierMultiplier').textContent = `Earn Multiplier: ${Number(wallet.tier_multiplier || 1).toFixed(2)}x`;
            document.getElementById('kpiLifetimeCoins').textContent = `${wallet.lifetime_earned_coins ?? 0} Coins`;
            document.getElementById('kpiReferralCode').textContent = wallet.referral_code || '--';

            const fill = document.getElementById('tierProgressFill');
            if (fill) {
                fill.style.width = `${Math.min(100, Math.max(0, Number(progress.progress_pct || 0)))}%`;
            }
            const nextLabel = progress.next_tier
                ? `${progress.coins_to_next_tier} coins to ${progress.next_tier}`
                : 'Highest tier unlocked!';
            document.getElementById('kpiTierNext').textContent = nextLabel;

            const birthSel = document.getElementById('selBirthMonth');
            if (birthSel && wallet.birth_month) {
                birthSel.value = String(wallet.birth_month);
            }
        }

        async loadWallet() {
            const wallet = await this.apiFetch('/loyalty/wallet');
            this.renderWallet(wallet);
        }

        async loadVouchers() {
            const data = await this.apiFetch('/loyalty/vouchers');
            const rows = data?.vouchers || [];
            const grid = document.getElementById('voucherGrid');
            if (!grid) return;

            grid.innerHTML = rows.length
                ? rows.map((v) => `
                    <div class="voucher-tile">
                        <div class="d-flex justify-content-between align-items-center mb-1">
                            <strong><code>${escapeHtml(v.voucher_code)}</code></strong>
                            <span class="badge ${v.status === 'ISSUED' ? 'bg-success' : 'bg-secondary'}">${escapeHtml(v.status)}</span>
                        </div>
                        <div class="small fw-bold text-primary">${escapeHtml(v.voucher_type)} &bull; Rs ${escapeHtml(v.discount_inr)} Off</div>
                        <div class="small text-muted">Min Order: Rs ${escapeHtml(v.min_order_inr)} | Valid Until: ${escapeHtml(v.valid_until)}</div>
                        ${v.status === 'ISSUED' ? `<button type="button" class="btn btn-outline-primary btn-sm mt-2" data-use-voucher="${escapeHtml(v.voucher_code)}">Use on Invoice</button>` : ''}
                    </div>
                `).join('')
                : '<div class="text-muted small">No reward vouchers issued yet.</div>';

            grid.querySelectorAll('[data-use-voucher]').forEach((btn) => {
                btn.addEventListener('click', () => {
                    const input = document.getElementById('txtVoucherCode');
                    if (input) input.value = btn.getAttribute('data-use-voucher') || '';
                });
            });
        }

        async loadReferrals() {
            const data = await this.apiFetch('/loyalty/referrals');
            const sent = data?.sent_referrals || [];
            const received = data?.received_referral;
            const box = document.getElementById('referralSummaryBox');
            if (!box) return;

            const receivedLine = received
                ? `<div>Applied Code: <code>${escapeHtml(received.referral_code_used)}</code> (${escapeHtml(received.status)})</div>`
                : '<div>No incoming referral code applied yet.</div>';
            const sentList = sent.length
                ? `<div class="mt-2"><strong>Friends Invited (${sent.length}):</strong> ${sent.map((r) => `${escapeHtml(r.referral_ref)} [${escapeHtml(r.status)}]`).join(', ')}</div>`
                : '<div class="mt-1">Share your referral code to earn 150 bonus coins on each friend\'s first completed repair!</div>';
            box.innerHTML = `${receivedLine}${sentList}`;
        }

        async loadLedger() {
            const txnType = document.getElementById('selTxnFilter')?.value || '';
            const qs = txnType ? `?txn_type=${encodeURIComponent(txnType)}` : '';
            const data = await this.apiFetch(`/loyalty/ledger${qs}`);
            const rows = data?.transactions || [];
            const tbody = document.getElementById('ledgerTableBody');
            if (!tbody) return;

            tbody.innerHTML = rows.length
                ? rows.map((t) => {
                    const sign = Number(t.delta_coins) > 0 ? `+${t.delta_coins}` : String(t.delta_coins);
                    const cls = Number(t.delta_coins) >= 0 ? 'text-success fw-bold' : 'text-danger fw-bold';
                    return `
                        <tr>
                            <td><code>${escapeHtml(t.txn_ref)}</code></td>
                            <td>${escapeHtml(t.txn_type)}</td>
                            <td class="${cls}">${escapeHtml(sign)}</td>
                            <td>${escapeHtml(t.balance_after)}</td>
                            <td>${escapeHtml(t.reference_booking_id || '-')}</td>
                            <td>${escapeHtml(t.description || '')}</td>
                            <td>${escapeHtml(t.expires_on || '-')}</td>
                            <td>${escapeHtml((t.created_at || '').slice(0, 10))}</td>
                        </tr>
                    `;
                }).join('')
                : '<tr><td colspan="8" class="text-muted small">No ledger transactions found.</td></tr>';
        }

        async refreshAll() {
            await Promise.all([
                this.loadWallet(),
                this.loadVouchers(),
                this.loadReferrals(),
                this.loadLedger(),
            ]);
        }

        readRedeemPayload() {
            const voucherVal = (document.getElementById('txtVoucherCode')?.value || '').trim();
            const bookingVal = (document.getElementById('txtBookingRef')?.value || '').trim();
            return {
                invoice_amount_inr: document.getElementById('numInvoiceAmount')?.value,
                coins_to_redeem: Number(document.getElementById('numCoinsToRedeem')?.value || 0),
                voucher_code: voucherVal || null,
                reference_booking_id: bookingVal || null,
            };
        }

        bindEvents() {
            document.getElementById('btnCopyReferral')?.addEventListener('click', async () => {
                const code = this.currentWallet?.referral_code;
                if (!code) return;
                try {
                    if (navigator.clipboard?.writeText) {
                        await navigator.clipboard.writeText(code);
                    }
                    this.showAlert(`Copied referral code ${code}.`, 'success');
                } catch (_err) {
                    this.showAlert(`Your referral code is ${code}.`, 'info');
                }
            });

            document.getElementById('btnPreviewRedeem')?.addEventListener('click', async () => {
                try {
                    const res = await this.apiFetch('/loyalty/redeem/preview', {
                        method: 'POST',
                        body: JSON.stringify(this.readRedeemPayload()),
                    });
                    document.getElementById('redeemBreakdownBox').textContent =
                        `Invoice: Rs ${res.original_invoice_inr} | Max Allowed Coins (20%): ${res.max_allowed_coins} | ` +
                        `Coin Discount: Rs ${res.coin_discount_inr} | Voucher Discount: Rs ${res.voucher_discount_inr} | ` +
                        `Net Payable: Rs ${res.net_payable_inr}`;
                } catch (err) {
                    this.showAlert(err.message, 'danger');
                }
            });

            document.getElementById('redeemForm')?.addEventListener('submit', async (ev) => {
                ev.preventDefault();
                try {
                    const res = await this.apiFetch('/loyalty/redeem', {
                        method: 'POST',
                        body: JSON.stringify(this.readRedeemPayload()),
                    });
                    this.showAlert(`Redeemed Rs ${res.total_discount_inr}! Net payable: Rs ${res.net_payable_inr}.`, 'success');
                    document.getElementById('redeemBreakdownBox').textContent =
                        `Applied ${res.coins_redeemed} coins (Rs ${res.coin_discount_inr}) + Voucher Rs ${res.voucher_discount_inr}. ` +
                        `Remaining balance: ${res.remaining_coin_balance} coins.`;
                    await this.refreshAll();
                } catch (err) {
                    this.showAlert(err.message, 'danger');
                }
            });

            document.getElementById('birthMonthForm')?.addEventListener('submit', async (ev) => {
                ev.preventDefault();
                try {
                    const month = document.getElementById('selBirthMonth')?.value;
                    const updated = await this.apiFetch('/loyalty/wallet/preferences', {
                        method: 'PATCH',
                        body: JSON.stringify({ birth_month: Number(month) }),
                    });
                    this.renderWallet(updated);
                    this.showAlert('Birth month preference saved.', 'success');
                } catch (err) {
                    this.showAlert(err.message, 'danger');
                }
            });

            document.getElementById('btnClaimBirthday')?.addEventListener('click', async () => {
                try {
                    const res = await this.apiFetch('/loyalty/birthday-gift', {
                        method: 'POST',
                        body: JSON.stringify({}),
                    });
                    this.showAlert(
                        `Birthday gift claimed! Voucher ${res.birthday_voucher?.voucher_code} issued.`,
                        'success'
                    );
                    await this.refreshAll();
                } catch (err) {
                    this.showAlert(err.message, 'danger');
                }
            });

            document.getElementById('applyReferralForm')?.addEventListener('submit', async (ev) => {
                ev.preventDefault();
                try {
                    const code = document.getElementById('txtApplyReferralCode')?.value;
                    await this.apiFetch('/loyalty/referrals/apply', {
                        method: 'POST',
                        body: JSON.stringify({ referral_code: code }),
                    });
                    ev.target.reset();
                    this.showAlert('Referral code applied! Rewards unlock on your first completed booking.', 'success');
                    await this.refreshAll();
                } catch (err) {
                    this.showAlert(err.message, 'danger');
                }
            });

            document.getElementById('selTxnFilter')?.addEventListener('change', () => {
                this.loadLedger().catch((err) => this.showAlert(err.message, 'danger'));
            });
        }

        async init() {
            this.bindEvents();
            try {
                await this.refreshAll();
            } catch (err) {
                this.showAlert(err.message, 'warning');
            }
        }
    }

    if (typeof document !== 'undefined') {
        document.addEventListener('DOMContentLoaded', () => {
            const ctrl = new LoyaltyRewardsController();
            ctrl.init();
        });
    }
})();
