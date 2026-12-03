"use client";

import { Children, isValidElement, type ReactNode } from "react";
import ReactMarkdown, { type Components } from "react-markdown";

/**
 * Splits text children into words that fade in as they mount. While an answer
 * streams, earlier words keep their keys and stay put, so only the newly
 * arrived words animate.
 */
function words(children: ReactNode, animate: boolean): ReactNode {
  if (!animate) return children;
  return Children.map(children, (child) => {
    if (typeof child !== "string") return isValidElement(child) ? child : child;
    return child.split(/(\s+)/).map((part, i) =>
      /^\s+$/.test(part) || part === "" ? part : <span key={i} className="word-in">{part}</span>,
    );
  });
}

export function AnimatedMarkdown({ content, animate }: { content: string; animate: boolean }) {
  const wrap = (Tag: keyof React.JSX.IntrinsicElements) => {
    const Component = ({ children }: { children?: ReactNode }) => {
      const El = Tag as "p";
      return <El>{words(children, animate)}</El>;
    };
    Component.displayName = `Animated(${String(Tag)})`;
    return Component;
  };
  const components: Components = {
    p: wrap("p"), li: wrap("li"), strong: wrap("strong"), em: wrap("em"),
    h1: wrap("h3"), h2: wrap("h3"), h3: wrap("h3"), td: wrap("td"),
  };
  return <ReactMarkdown components={components}>{content}</ReactMarkdown>;
}
