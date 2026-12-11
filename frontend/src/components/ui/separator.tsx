import * as React from "react";
import * as SeparatorPrimitive from "@radix-ui/react-separator";
import { cn } from "@/lib/utils";
import { SeparatorOrientation } from "@/lib/types";

const ORIENTATION_CLASSES: Record<SeparatorOrientation, string> = {
  [SeparatorOrientation.HORIZONTAL]: "h-[1px] w-full",
  [SeparatorOrientation.VERTICAL]: "h-full w-[1px]",
};

const Separator = React.forwardRef<
  React.ElementRef<typeof SeparatorPrimitive.Root>,
  React.ComponentPropsWithoutRef<typeof SeparatorPrimitive.Root>
>(
  (
    {
      className,
      orientation = SeparatorOrientation.HORIZONTAL,
      decorative = true,
      ...props
    },
    ref
  ) => (
    <SeparatorPrimitive.Root
      ref={ref}
      decorative={decorative}
      orientation={orientation}
      className={cn(
        "shrink-0 bg-border",
        ORIENTATION_CLASSES[orientation as SeparatorOrientation] ??
          ORIENTATION_CLASSES[SeparatorOrientation.HORIZONTAL],
        className
      )}
      {...props}
    />
  )
);
Separator.displayName = SeparatorPrimitive.Root.displayName;

export { Separator };
