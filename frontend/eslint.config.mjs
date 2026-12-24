import next from "eslint-config-next";
import typescript from "eslint-config-next/typescript";

const config = [...next, ...typescript, { ignores: [".next/**", "public/pyodide/**", "next-env.d.ts", "playwright-report/**", "test-results/**"] }];

export default config;
