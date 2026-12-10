import { render, screen, fireEvent } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { AuthProvider } from "./context/AuthContext";
import { LoginPage } from "./pages/LoginPage";
import { RiskBadge, StatusBadge } from "./components/Badges";

vi.mock("./api/endpoints", () => ({
  authApi: {
    login: vi.fn().mockResolvedValue({
      access_token: "a",
      refresh_token: "b",
      token_type: "bearer",
      expires_in: 1800,
      user: {
        id: "1",
        email: "analyst@fraudshield.bank",
        full_name: "Marcus Vance",
        is_active: true,
        last_login_at: null,
        created_at: new Date().toISOString(),
        role: { id: 2, name: "fraud_analyst", description: "", permissions: [] },
      },
    }),
    register: vi.fn(),
    logout: vi.fn(),
    me: vi.fn(),
  },
}));

describe("FraudShield Frontend UI", () => {
  it("renders Login page with role quick-fill buttons and switches to register mode", () => {
    render(
      <MemoryRouter>
        <AuthProvider>
          <LoginPage />
        </AuthProvider>
      </MemoryRouter>
    );

    expect(screen.getByText(/FraudShield Enterprise/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /^Administrator$/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /^Fraud Analyst$/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /^Viewer$/i })).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Register \(Viewer\)/i }));
    expect(screen.getByPlaceholderText(/Jordan Blake/i)).toBeInTheDocument();
  });

  it("renders RiskBadge and StatusBadge with expected text", () => {
    render(
      <div>
        <RiskBadge category="critical" score={91} />
        <StatusBadge status="confirmed_fraud" />
      </div>
    );

    expect(screen.getByText(/critical/i)).toBeInTheDocument();
    expect(screen.getByText(/\(91\)/)).toBeInTheDocument();
    expect(screen.getByText(/confirmed fraud/i)).toBeInTheDocument();
  });
});
