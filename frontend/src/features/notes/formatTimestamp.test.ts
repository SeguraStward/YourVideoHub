import { formatTimestamp } from "./formatTimestamp";

describe("formatTimestamp", () => {
  it.each([
    [0, "0:00"],
    [7, "0:07"],
    [83.9, "1:23"], // whole seconds, rounded down: you land at or just before the moment
    [600, "10:00"],
    [3600, "1:00:00"],
    [3661.5, "1:01:01"],
  ])("formats %s seconds as %s", (seconds, expected) => {
    expect(formatTimestamp(seconds)).toBe(expected);
  });
});
