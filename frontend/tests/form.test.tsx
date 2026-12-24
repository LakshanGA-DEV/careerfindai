import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { describe, expect, it } from "vitest";
import { Chips, Field, Input, SkillPicker } from "@/components/ui/form";
import type { Catalog } from "@/lib/types";

const SKILLS = [
  { key: "python", name: "Python", category: "language", aliases: ["py"] },
  { key: "postgresql", name: "PostgreSQL", category: "database", aliases: ["postgres"] },
  { key: "docker", name: "Docker", category: "tool", aliases: [] },
] as unknown as Catalog["skills"];

function Picker() {
  const [value, setValue] = useState<string[]>(["docker"]);
  return <SkillPicker id="s" skills={SKILLS} value={value} onChange={setValue} />;
}

describe("skill picker", () => {
  it("adds by keyboard, hides chosen skills and removes them", async () => {
    render(<Picker />);
    const box = screen.getByRole("combobox");
    await userEvent.type(box, "py{Enter}");
    expect(screen.getByRole("button", { name: "Remove Python" })).toBeVisible();
    await userEvent.type(box, "docker");
    expect(screen.queryByRole("option", { name: /^Docker/ })).toBeNull();
    await userEvent.clear(box);
    await userEvent.click(screen.getByRole("button", { name: "Remove Docker" }));
    expect(screen.queryByRole("button", { name: "Remove Docker" })).toBeNull();
  });
  it("does not accept a skill that is not in the list", async () => {
    render(<Picker />);
    await userEvent.type(screen.getByRole("combobox"), "zzzz{Enter}");
    expect(screen.getAllByRole("button", { name: /^Remove/ })).toHaveLength(1);
  });
});

describe("fields", () => {
  it("connects label, error and state for screen readers", () => {
    render(
      <Field label="Email" error="Enter a valid email address">
        {(ids) => <Input {...ids} />}
      </Field>,
    );
    const input = screen.getByLabelText("Email");
    expect(input).toBeInvalid();
    expect(input).toHaveAccessibleDescription("Enter a valid email address");
  });
  it("chips report whether they are on", async () => {
    function Days() {
      const [value, setValue] = useState([0]);
      return (
        <Chips
          label="Days"
          multiple
          value={value}
          onChange={setValue}
          options={[
            { value: 0, label: "Mon" },
            { value: 1, label: "Tue" },
          ]}
        />
      );
    }
    render(<Days />);
    await userEvent.click(screen.getByRole("button", { name: "Tue" }));
    await userEvent.click(screen.getByRole("button", { name: "Mon" }));
    expect(screen.getByRole("button", { name: "Tue" })).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByRole("button", { name: "Mon" })).toHaveAttribute("aria-pressed", "false");
  });
});
