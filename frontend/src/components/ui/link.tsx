"use client";

import * as React from "react";
import NextLink, { type LinkProps as NextLinkProps } from "next/link";
import { cn } from "@/lib/utils";

type LinkProps = NextLinkProps & {
  className?: string;
  children?: React.ReactNode;
};

const Link = React.forwardRef<HTMLAnchorElement, LinkProps>(
  ({ className, children, ...props }, ref) => (
    <NextLink
      ref={ref}
      className={cn(
        "text-primary font-medium transition-colors hover:underline",
        className
      )}
      {...props}
    >
      {children}
    </NextLink>
  )
);
Link.displayName = "Link";

export { Link };
