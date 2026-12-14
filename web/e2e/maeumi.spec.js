// @ts-check
/**
 * E2E 시나리오: "위기 문장을 입력한 treatment 사용자가 큰 전화 버튼을 누른다"
 *   1) 서버가 treatment 로 할당하는 새 사용자로 접속 (?as=<id>) → /flags 에서 treatment 를 받는다
 *   2) 위기 문장 판정 → 새 위기 화면(큰 '지금 109에 전화하기' 버튼)이 보인다
 *   3) 버튼 클릭 → 서버 실험 요약에 treatment 노출 1·전환 1 이 집계된다
 * 매 실행마다 새 익명 사용자를 만들어(서버가 treatment 로 할당하는 ID) 지표 증가를 정확히 확인한다.
 * 실패하면 스크린샷이 test-results/ 에 저장되고 CI 가 아티팩트로 올린다.
 * E2E_FORCE_FAIL=1 이면 마지막에 일부러 실패해 아티팩트 저장을 검증한다.
 */
const { test, expect } = require('@playwright/test');

const API = process.env.E2E_API_URL || 'http://127.0.0.1:8000';

/** 서버 할당 결과가 원하는 변형인 새 사용자 ID 를 찾는다 (할당은 결정적이라 재현 가능) */
async function userWithVariant(request, variant) {
  for (let i = 0; i < 50; i += 1) {
    const id = `e2e-${Date.now().toString(36)}-${i}`;
    const snap = await (await request.get(`${API}/flags?user_id=${id}`)).json();
    if (snap.experiments.crisis_ui_v2 === variant) return id;
  }
  throw new Error(`${variant} 사용자를 찾지 못함`);
}

test.describe('기능 시나리오', () => {
  // 첫 화면 인트로(→ 회원가입 창)는 이미 본 상태로 시작한다. 인트로 자체는 아래 별도 시나리오에서 검사
  test.beforeEach(async ({ page }) => {
    await page.addInitScript(() => window.sessionStorage.setItem('maeumi_intro_seen', '1'));
  });

test('treatment 사용자: 위기 판정 → 전화 버튼 → 실험 지표 집계', async ({ page, request }) => {
  const user = await userWithVariant(request, 'treatment');
  const before = await (await request.get(`${API}/experiments/crisis_ui_v2/summary`)).json();
  const beforeT = before.variants.treatment || { exposed: 0, converted: 0 };

  await page.goto(`/?as=${user}`);
  await expect(page.locator('#flag-info')).toContainText('treatment');
  await expect(page.locator('#st-state')).toContainText('정상');

  // tel: 링크가 실제 전화 앱을 열지 않게 기본 동작만 막는다 (클릭 이벤트 추적은 그대로)
  await page.evaluate(() => {
    document.addEventListener('click', (e) => {
      if (e.target instanceof Element && e.target.closest('a[href^="tel:"]')) e.preventDefault();
    }, true);
  });

  await page.getByRole('tab', { name: '위기 신호 감지' }).click(); // 위기 체험은 세 번째 탭 안에 있다
  await page.getByRole('button', { name: '위기 문장' }).click();
  await page.getByRole('button', { name: '판단하기' }).click();

  const call = page.locator('.btn-call');
  await expect(call).toBeVisible();
  await expect(call).toHaveText(/지금 109에 전화하기/);
  await expect(page.locator('#result')).toContainText('혼자 견디지 않아도 괜찮아요');
  await call.click();

  await expect
    .poll(async () => {
      const s = await (await request.get(`${API}/experiments/crisis_ui_v2/summary`)).json();
      return s.variants.treatment || { exposed: 0, converted: 0 };
    }, { timeout: 10_000 })
    .toMatchObject({ exposed: beforeT.exposed + 1, converted: beforeT.converted + 1 });

  if (process.env.E2E_FORCE_FAIL === '1') {
    // 아티팩트(스크린샷) 저장 검증용 의도적 실패
    await expect(page.locator('#this-element-does-not-exist'), '의도된 실패: 스크린샷 아티팩트 검증').toBeVisible({ timeout: 2000 });
  }
});

test('control 사용자: 기존 위기 화면 (전화 큰 버튼 없음)', async ({ page }) => {
  await page.goto('/?as=qa-control');
  await expect(page.locator('#flag-info')).toContainText('control');
  await page.getByRole('tab', { name: '위기 신호 감지' }).click(); // 위기 체험은 세 번째 탭 안에 있다
  await page.getByRole('button', { name: '위기 문장' }).click();
  await page.getByRole('button', { name: '판단하기' }).click();
  await expect(page.locator('#result')).toContainText('도움이 필요할 수 있는 표현');
  await expect(page.locator('.btn-call')).toHaveCount(0);
});
});

test('첫 방문: 마으미 인사 3문장이 차례로 나온 뒤 회원가입 창이 열린다', async ({ page }) => {
  await page.goto('/');
  const intro = page.getByRole('dialog', { name: '마으미 소개' });
  await expect(intro).toBeVisible();
  await expect(page.locator('#intro-line')).toHaveText('안녕하세요, 저는 마으미예요!');
  await expect(page.locator('#intro-line')).toHaveText(/털어놓을 준비 되셨나요/, { timeout: 5000 });
  await expect(page.locator('#intro-line')).toHaveText('마으미에게 오신 것을 환영해요!', { timeout: 5000 });
  await expect(intro).toBeHidden({ timeout: 5000 });
  await expect(page.locator('#auth-dialog')).toBeVisible();
  await expect(page.locator('#auth-title')).toHaveText('마으미 회원가입');

  // 새로고침하면 같은 세션에서는 인트로를 다시 보여 주지 않는다
  await page.reload();
  await expect(intro).toBeHidden();
});

test('인트로 건너뛰기 → 바로 회원가입 창', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: '건너뛰기 →' }).click();
  await expect(page.locator('#auth-dialog')).toBeVisible();
  await expect(page.locator('#auth-pw2-field')).toBeVisible();
});
