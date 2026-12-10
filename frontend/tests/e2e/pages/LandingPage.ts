import type { Locator, Page } from "@playwright/test";

export class LandingPage {
  readonly page: Page;
  readonly navBrand: Locator;
  readonly footerBrand: Locator;
  readonly heading: Locator;
  readonly logInLink: Locator;
  readonly signUpLink: Locator;
  readonly goToAppLink: Locator;
  readonly howItWorksLink: Locator;
  readonly howItWorksSection: Locator;

  constructor(page: Page) {
    this.page = page;
    this.navBrand = page.locator('nav a[href="/"]').first();
    this.footerBrand = page.locator('footer a[href="/"]').first();
    this.heading = page.getByRole("heading", {
      name: "Math confidence, built one solution at a time.",
    });
    this.logInLink = page.locator("nav").getByRole("link", { name: "Log In" });
    this.signUpLink = page.locator("nav").getByRole("link", { name: "Sign Up" });
    this.goToAppLink = page.locator("nav").getByRole("link", { name: "Go to app" });
    this.howItWorksLink = page.getByRole("link", { name: "See how it works" });
    this.howItWorksSection = page.locator("#how-it-works");
  }

  async goto() {
    // domcontentloaded, not load: Clerk's external JS can delay `load`.
    await this.page.goto("/", { waitUntil: "domcontentloaded" });
  }
}
