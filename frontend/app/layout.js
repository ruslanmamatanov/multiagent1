export const metadata = {
  title: "Multi-Agent AI Analyst",
  description: "Supervisor multi-agent system — live trace UI",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body style={{ margin: 0, fontFamily: "-apple-system, Segoe UI, Roboto, sans-serif" }}>
        {children}
      </body>
    </html>
  );
}
