import { expect, test } from '@playwright/test'

test('studio loads', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Studio' })).toBeVisible()
  await expect(page.getByLabel('Script')).toBeVisible()
})