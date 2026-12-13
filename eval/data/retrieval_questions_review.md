# Retrieval question review

Each positive question quotes the proposed answer chunk, the passage that states the formula or definition.
answer_confidence is confident when that passage was checked for the statement, and unsure when the statement might sit in a neighboring chunk.

## Q1. What is a vertical asymptote?

Section: 2.2 The Limit of a Function
Also acceptable: 4.6 Limits at Infinity and Asymptotes
Answer confidence: confident
Why the primary chunk: Defines the line x=a as a vertical asymptote when the limit is infinite.
Primary answer chunk: c78aa3c602e0012c

Chunk `c78aa3c602e0012c`, primary, 2.2 The Limit of a Function, example

It is useful to point out that functions of the form $f(x)=1\text{/}(x-a)^{n},$ where n is a positive integer, have infinite limits as x approaches a from either the left or right (Figure 2.20). These limits are summarized in Section 2.2.

Figure 2.20. The function $f(x)=1\text{/}(x-a)^{n}$ has infinite limits at a.

Theorem: Infinite Limits from Positive Integers

If n is a positive even integer, then

$$
\lim_{x\to a}\frac{1}{(x-a)^{n}}=+\infty.
$$

If n is a positive odd integer, then

$$
\lim_{x\to a^{+}}\frac{1}{(x-a)^{n}}=+\infty
$$

and

$$
\lim_{x\to a^{-}}\frac{1}{(x-a)^{n}}=-\infty.
$$

We should also point out that in the graphs of $f(x)=1\text{/}(x-a)^{n},$ points on the graph having x-coordinates very near to a are very close to the vertical line $x=a.$ That is, as x approaches a, the points on the graph of $f(x)$ are closer to the line $x=a.$ The line $x=a$ is called a vertical asymptote of the graph. We formally define a vertical asymptote as follows:

Let $f(x)$ be a function. If any of the following conditions hold, then the line $x=a$ is a vertical asymptote of $f(x).$

$$
\begin{aligned}\lim_{x\to a^{-}}f(x) & = & +\infty \,\text{or}\,-\infty \\ \lim_{x\to a^{+}}f(x) & = & +\infty \,\text{or}\,-\infty \\ & \,\text{or} & \\ \lim_{x\to a}f(x) & = & +\infty \,\text{or}\,-\infty\end{aligned}
$$

Example 2.10

Finding a Vertical Asymptote

Evaluate each of the following limits using Section 2.2. Identify any vertical asymptotes of the function $f(x)=1\text{/}(x+3)^{4}.$

1. $\lim_{x\to {-3}^{-}}\frac{1}{(x+3)^{4}}$
2. $\lim_{x\to {-3}^{+}}\frac{1}{(x+3)^{4}}$
3. $\lim_{x\to -3}\frac{1}{(x+3)^{4}}$

Solution

We can use Section 2.2 directly.

1. $\lim_{x\to {-3}^{-}}\frac{1}{(x+3)^{4}}=+\infty$
2. $\lim_{x\to {-3}^{+}}\frac{1}{(x+3)^{4}}=+\infty$
3. $\lim_{x\to -3}\frac{1}{(x+3)^{4}}=+\infty$

The function $f(x)=1\text{/}(x+3)^{4}$ has a vertical asymptote of $x=-3.$

Chunk `33aee808f54ab566`, also answers, 2.2 The Limit of a Function, definition

The Limit of a Function. vertical asymptote: A function has a vertical asymptote at $x=a$ if the limit as x approaches a from the right or left is infinite

## Q2. What do you call the vertical line a graph runs toward when the function values grow without bound?

Section: 2.2 The Limit of a Function
Also acceptable: 4.6 Limits at Infinity and Asymptotes
Answer confidence: confident
Why the primary chunk: Same definition. The vertical line the graph runs toward is x=a.
Primary answer chunk: c78aa3c602e0012c

Chunk `c78aa3c602e0012c`, primary, 2.2 The Limit of a Function, example

It is useful to point out that functions of the form $f(x)=1\text{/}(x-a)^{n},$ where n is a positive integer, have infinite limits as x approaches a from either the left or right (Figure 2.20). These limits are summarized in Section 2.2.

Figure 2.20. The function $f(x)=1\text{/}(x-a)^{n}$ has infinite limits at a.

Theorem: Infinite Limits from Positive Integers

If n is a positive even integer, then

$$
\lim_{x\to a}\frac{1}{(x-a)^{n}}=+\infty.
$$

If n is a positive odd integer, then

$$
\lim_{x\to a^{+}}\frac{1}{(x-a)^{n}}=+\infty
$$

and

$$
\lim_{x\to a^{-}}\frac{1}{(x-a)^{n}}=-\infty.
$$

We should also point out that in the graphs of $f(x)=1\text{/}(x-a)^{n},$ points on the graph having x-coordinates very near to a are very close to the vertical line $x=a.$ That is, as x approaches a, the points on the graph of $f(x)$ are closer to the line $x=a.$ The line $x=a$ is called a vertical asymptote of the graph. We formally define a vertical asymptote as follows:

Let $f(x)$ be a function. If any of the following conditions hold, then the line $x=a$ is a vertical asymptote of $f(x).$

$$
\begin{aligned}\lim_{x\to a^{-}}f(x) & = & +\infty \,\text{or}\,-\infty \\ \lim_{x\to a^{+}}f(x) & = & +\infty \,\text{or}\,-\infty \\ & \,\text{or} & \\ \lim_{x\to a}f(x) & = & +\infty \,\text{or}\,-\infty\end{aligned}
$$

Example 2.10

Finding a Vertical Asymptote

Evaluate each of the following limits using Section 2.2. Identify any vertical asymptotes of the function $f(x)=1\text{/}(x+3)^{4}.$

1. $\lim_{x\to {-3}^{-}}\frac{1}{(x+3)^{4}}$
2. $\lim_{x\to {-3}^{+}}\frac{1}{(x+3)^{4}}$
3. $\lim_{x\to -3}\frac{1}{(x+3)^{4}}$

Solution

We can use Section 2.2 directly.

1. $\lim_{x\to {-3}^{-}}\frac{1}{(x+3)^{4}}=+\infty$
2. $\lim_{x\to {-3}^{+}}\frac{1}{(x+3)^{4}}=+\infty$
3. $\lim_{x\to -3}\frac{1}{(x+3)^{4}}=+\infty$

The function $f(x)=1\text{/}(x+3)^{4}$ has a vertical asymptote of $x=-3.$

Chunk `33aee808f54ab566`, also answers, 2.2 The Limit of a Function, definition

The Limit of a Function. vertical asymptote: A function has a vertical asymptote at $x=a$ if the limit as x approaches a from the right or left is infinite

## Q3. How do the limit laws let me evaluate a limit by breaking it into simpler pieces?

Section: 2.3 The Limit Laws
Answer confidence: confident
Why the primary chunk: States the limit laws for sums and products.
Primary answer chunk: 968a43afadffd863

Chunk `968a43afadffd863`, primary, 2.3 The Limit Laws, example

Theorem: Limit Laws

Let $f(x)$ and $g(x)$ be defined for all $x\ne a$ over some open interval containing a. Assume that L and M are real numbers such that $\lim_{x\to a}f(x)=L$ and $\lim_{x\to a}g(x)=M.$ Let c be a constant. Then, each of the following statements holds:

Sum law for limits: $\lim_{x\to a}(f(x)+g(x))=\lim_{x\to a}f(x)+\lim_{x\to a}g(x)=L+M$

Difference law for limits: $\lim_{x\to a}(f(x)-g(x))=\lim_{x\to a}f(x)-\lim_{x\to a}g(x)=L-M$

Constant multiple law for limits: $\lim_{x\to a}cf(x)=c\cdot \lim_{x\to a}f(x)=cL$

Product law for limits: $\lim_{x\to a}(f(x)\cdot g(x))=\lim_{x\to a}f(x)\cdot \lim_{x\to a}g(x)=L\cdot M$

Quotient law for limits: $\lim_{x\to a}\frac{f(x)}{g(x)}=\frac{\lim_{x\to a}f(x)}{\lim_{x\to a}g(x)}=\frac{L}{M}$ for $M\ne 0$

Power law for limits: $\lim_{x\to a}(f(x))^{n}=(\lim_{x\to a}f(x))^{n}=L^{n}$ for every positive integer n.

Root law for limits: $\lim_{x\to a}\sqrt[n]{f(x)}=\sqrt[n]{\lim_{x\to a}f(x)}=\sqrt[n]{L}$ for all L if n is odd and for $L\ge 0$ if n is even and $f(x)\ge 0$.

We now practice applying these limit laws to evaluate a limit.

Example 2.14

Evaluating a Limit Using Limit Laws

Use the limit laws to evaluate $\lim_{x\to -3}(4x+2).$

Solution

Let’s apply the limit laws one step at a time to be sure we understand how they work. We need to keep in mind the requirement that, at each application of a limit law, the new limits must exist for the limit law to be applied.
 $\begin{aligned}\lim_{x\to -3}(4x+2) & =\lim_{x\to -3}4x+\lim_{x\to -3}2 & & & \text{Apply the sum law.} \\ & =4\cdot \lim_{x\to -3}x+\lim_{x\to -3}2 & & & \text{Apply the constant multiple law.} \\ & =4\cdot (-3)+2=-10. & & & \text{Apply the basic limit results and simplify.}\end{aligned}$

Confirm these. They mention the topic, and the statement may be incomplete.

Unsure `47a4ab72f9de75b6`, 2.3 The Limit Laws: The Limit Laws. limit laws: the individual properties of limits; for each of the individual laws, let $f(x)$ and $g(x)$ be defined for all $x\ne a$ over some open interval containing a; assume that L and M are real numbers so that $\lim_{x\to a}f(x)=L$ and $\lim_{x\to a}g(x)=M;$ let c be a constant

## Q4. What has to be true of the limit and the function value before I can say a function is continuous at a point?

Section: 2.4 Continuity
Answer confidence: confident
Why the primary chunk: States the three conditions, including the limit equal to the function value.
Primary answer chunk: 36c37b8ed8d313a6

Chunk `36c37b8ed8d313a6`, primary, 2.4 Continuity, definition

Continuity. continuity at a point: A function $f(x)$ is continuous at a point a if and only if the following three conditions are satisfied: (1) $f(a)$ is defined, (2) $\lim_{x\to a}f(x)$ exists, and (3) $\lim_{x\to a}f(x)=f(a)$

## Q5. What is the precise epsilon-delta definition of a limit?

Section: 2.5 The Precise Definition of a Limit
Answer confidence: confident
Why the primary chunk: Writes the epsilon-delta definition.
Primary answer chunk: 9ba1da7ed24ede61

Chunk `9ba1da7ed24ede61`, primary, 2.5 The Precise Definition of a Limit, prose

Learning objectives

- Describe the epsilon-delta definition of a limit.
- Apply the epsilon-delta definition to find the limit of a function.
- Describe the epsilon-delta definitions of one-sided limits and infinite limits.
- Use the epsilon-delta definition to prove the limit laws.

By now you have progressed from the very informal definition of a limit in the introduction of this chapter to the intuitive understanding of a limit. At this point, you should have a very strong intuitive sense of what the limit of a function means and how you can find it. In this section, we convert this intuitive idea of a limit into a formal definition using precise mathematical language. The formal definition of a limit is quite possibly one of the most challenging definitions you will encounter early in your study of calculus; however, it is well worth any effort you make to reconcile it with your intuitive notion of a limit. Understanding this definition is the key that opens the door to a better understanding of calculus.

Quantifying Closeness

Before stating the formal definition of a limit, we must introduce a few preliminary ideas. Recall that the distance between two points a and b on a number line is given by $|a-b|.$

- The statement $|f(x)-L|<\epsilon$ may be interpreted as: The distance between $f(x)$ and L is less than ε.
- The statement $0<|x-a|<\delta$ may be interpreted as: $x\ne a$ and the distance between x and a is less than δ.

It is also important to look at the following equivalences for absolute value:

- The statement $|f(x)-L|<\epsilon$ is equivalent to the statement $L-\epsilon <f(x)<L+\epsilon.$
- The statement $0<|x-a|<\delta$ is equivalent to the statement $a-\delta <x<a+\delta$ and $x\ne a.$

With these clarifications, we can state the formal epsilon-delta definition of the limit.

Let $f(x)$ be defined for all $x\ne a$ over an open interval containing a. Let L be a real number. Then

$$
\lim_{x\to a}f(x)=L
$$

if, for every $\epsilon >0,$ there exists a $\delta >0,$ such that if $0<|x-a|<\delta,$ then $|f(x)-L|<\epsilon.$

Chunk `ca82844f51f2c36b`, also answers, 2.5 The Precise Definition of a Limit, definition

The Precise Definition of a Limit. epsilon-delta definition of the limit: $\lim_{x\to a}f(x)=L$ if for every $\epsilon >0,$ there exists a $\delta >0$ such that if $0<|x-a|<\delta,$ then $|f(x)-L|<\epsilon$

## Q6. How is the slope of the tangent line at a point written as a limit of secant slopes?

Section: 3.1 Defining the Derivative
Also acceptable: 2.1 A Preview of Calculus
Answer confidence: confident
Why the primary chunk: Equation 3.3 writes the tangent slope as a limit of a difference quotient.
Primary answer chunk: 232b452681376af8

Chunk `232b452681376af8`, primary, 3.1 Defining the Derivative, prose

View the development of the derivative with this applet.

These two expressions for calculating the slope of a secant line are illustrated in Figure 3.3. We will see that each of these two methods for finding the slope of a secant line is of value. Depending on the setting, we can choose one or the other. The primary consideration in our choice usually depends on ease of calculation.

Figure 3.3. We can calculate the slope of a secant line in either of two ways.

In Figure 3.4(a) we see that, as the values of $x$ approach $a,$ the slopes of the secant lines provide better estimates of the rate of change of the function at $a.$ Furthermore, the secant lines themselves approach the tangent line to the function at $a,$ which represents the limit of the secant lines. Similarly, Figure 3.4(b) shows that as the values of $h$ get closer to $0,$ the secant lines also approach the tangent line. The slope of the tangent line at $a$ is the rate of change of the function at $a,$ as shown in Figure 3.4(c).

Figure 3.4. The secant lines approach the tangent line (shown in green) as the second point approaches the first.

You can use this site to explore graphs to see if they have a tangent line at a point.

In Figure 3.5 we show the graph of $f(x)=\sqrt{x}$ and its tangent line at $(1,1)$ in a series of tighter intervals about $x=1.$ As the intervals become narrower, the graph of the function and its tangent line appear to coincide, making the values on the tangent line a good approximation to the values of the function for choices of $x$ close to $1.$ In fact, the graph of $f(x)$ itself appears to be locally linear in the immediate vicinity of $x=1.$

Figure 3.5. For values of $x$ close to $1,$ the graph of $f(x)=\sqrt{x}$ and its tangent line appear to coincide.

Formally we may define the tangent line to the graph of a function as follows.

Let $f(x)$ be a function defined in an open interval containing $a.$ The tangent line to $f(x)$ at $a$ is the line passing through the point $(a,f(a))$ having slope

$$
m_{\tan }=\lim_{x\to a}\frac{f(x)-f(a)}{x-a} \tag{3.3}
$$

provided this limit exists.

Equivalently, we may define the tangent line to $f(x)$ at $a$ to be the line passing through the point $(a,f(a))$ having slope

$$
m_{\tan }=\lim_{h\to 0}\frac{f(a+h)-f(a)}{h} \tag{3.4}
$$

provided this limit exists.

Just as we have used two different expressions to define the slope of a secant line, we use two different forms to define the slope of the tangent line. In this text we use both forms of the definition. As before, the choice of definition will depend on the setting. Now that we have formally defined a tangent line to a function at a point, we can use this definition to find equations of tangent lines.

Chunk `c4493efea88e13db`, also answers, 2.1 A Preview of Calculus, definition

A Preview of Calculus. tangent: A tangent line to the graph of a function at a point $(a,f(a))$ is the line that secant lines through $(a,f(a))$ approach as they are taken through points on the function with x-values that approach a; the slope of the tangent line to a graph at a measures the rate of change of the function at a

Confirm these. They mention the topic, and the statement may be incomplete.

Unsure `bd9c45e8262cc602`, 2.1 A Preview of Calculus: The secant to the function $f(x)$ through the points $(a,f(a))$ and $(x,f(x))$ is the line passing through these points. Its slope is given by $$ m_{\sec }=\frac{f(x)-f(a)}{x-a}. \tag{2.1} $$ The accuracy of approximating the rate of change of the function with a secant line depends on how close x is to a. As we see in Figure 2.5, if x is closer to a, the sl

## Q7. State the product rule for derivatives.

Section: 3.3 Differentiation Rules
Answer confidence: unsure
Why the primary chunk: Opens the product-rule theorem. Confirm the formula (fg)'=f'g+fg' is in this chunk and not the next one.
Primary answer chunk: 6b3248df652ba479

Chunk `6b3248df652ba479`, primary, 3.3 Differentiation Rules, theorem

The Product Rule

Now that we have examined the basic rules, we can begin looking at some of the more advanced rules. The first one examines the derivative of the product of two functions. Although it might be tempting to assume that the derivative of the product is the product of the derivatives, similar to the sum and difference rules, the product rule does not follow this pattern. To see why we cannot use this pattern, consider the function $f(x)=x^{2},$ whose derivative is $f'(x)=2x$ and not $\frac{d}{dx}(x)\cdot \frac{d}{dx}(x)=1\cdot 1=1.$

Theorem: Product Rule

Let $f(x)$ and $g(x)$ be differentiable functions. Then

$$
\frac{d}{dx}(f(x)g(x))=\frac{d}{dx}(f(x))\cdot g(x)+\frac{d}{dx}(g(x))\cdot f(x).
$$

That is,

$$
\text{if}\,j(x)=f(x)g(x),\text{then}\,j'(x)=f'(x)g(x)+g'(x)f(x).
$$

This means that the derivative of a product of two functions is the derivative of the first function times the second function plus the derivative of the second function times the first function.

Proof

We begin by assuming that $f(x)$ and $g(x)$ are differentiable functions. At a key point in this proof we need to use the fact that, since $g(x)$ is differentiable, it is also continuous. In particular, we use the fact that since $g(x)$ is continuous, $\lim_{h\to 0}g(x+h)=g(x).$

By applying the limit definition of the derivative to $j(x)=f(x)g(x),$ we obtain

$$
j'(x)=\lim_{h\to 0}\frac{f(x+h)g(x+h)-f(x)g(x)}{h}.
$$

By adding and subtracting $f(x)g(x+h)$ in the numerator, we have

$$
j'(x)=\lim_{h\to 0}\frac{f(x+h)g(x+h)-f(x)g(x+h)+f(x)g(x+h)-f(x)g(x)}{h}.
$$

After breaking apart this quotient and applying the sum law for limits, the derivative becomes

$$
j'(x)=\lim_{h\to 0}(\frac{f(x+h)g(x+h)-f(x)g(x+h)}{h})+\lim_{h\to 0}(\frac{f(x)g(x+h)-f(x)g(x)}{h}).
$$

Rearranging, we obtain

$$
j'(x)=\lim_{h\to 0}(\frac{f(x+h)-f(x)}{h}\cdot g(x+h))+\lim_{h\to 0}(\frac{g(x+h)-g(x)}{h}\cdot f(x)).
$$

By using the continuity of $g(x),$ the definition of the derivatives of $f(x)$ and $g(x),$ and applying the limit laws, we arrive at the product rule,

$$
j'(x)=f'(x)g(x)+g'(x)f(x).
$$

□

Chunk `c76be111b59a2543`, also answers, 3.3 Differentiation Rules, definition

Differentiation Rules. product rule: the derivative of a product of two functions is the derivative of the first function times the second function plus the derivative of the second function times the first function: $\frac{d}{dx}(f(x)g(x))=f'(x)g(x)+g'(x)f(x)$

## Q8. What is the derivative of sin x?

Section: 3.5 Derivatives of Trigonometric Functions
Answer confidence: confident
Why the primary chunk: States d/dx sin x = cos x.
Primary answer chunk: 1030f452d98a77d5

Chunk `1030f452d98a77d5`, primary, 3.5 Derivatives of Trigonometric Functions, theorem

Learning objectives

- Find the derivatives of the sine and cosine function.
- Find the derivatives of the standard trigonometric functions.
- Calculate the higher-order derivatives of the sine and cosine.

One of the most important types of motion in physics is simple harmonic motion, which is associated with such systems as an object with mass oscillating on a spring. Simple harmonic motion can be described by using either sine or cosine functions. In this section we expand our knowledge of derivative formulas to include derivatives of these and other trigonometric functions. We begin with the derivatives of the sine and cosine functions and then use them to obtain formulas for the derivatives of the remaining four trigonometric functions. Being able to calculate the derivatives of the sine and cosine functions will enable us to find the velocity and acceleration of simple harmonic motion.

Derivatives of the Sine and Cosine Functions

We begin our exploration of the derivative for the sine function by using the formula to make a reasonable guess at its derivative. Recall that for a function $f(x),$

$$
f'(x)=\lim_{h\to 0}\frac{f(x+h)-f(x)}{h}.
$$

Consequently, for values of $h$ very close to 0, $f'(x)\approx \frac{f(x+h)-f(x)}{h}.$ We see that by using $h=0.01,$

$$
\frac{d}{dx}(\sin \,x)\approx \frac{\sin \,(x+0.01)-\sin \,x}{0.01}
$$

By setting $D(x)=\frac{\sin \,(x+0.01)-\sin \,x}{0.01}$ and using a graphing utility, we can get a graph of an approximation to the derivative of $\sin \,x$ (Figure 3.25).

Figure 3.25. The graph of the function $D(x)$ looks a lot like a cosine curve.

Upon inspection, the graph of $D(x)$ appears to be very close to the graph of the cosine function. Indeed, we will show that

$$
\frac{d}{dx}(\sin \,x)=\cos \,x.
$$

If we were to follow the same steps to approximate the derivative of the cosine function, we would find that

$$
\frac{d}{dx}(\cos \,x)=-\sin \,x.
$$

Theorem: The Derivatives of sin x and cos x

The derivative of the sine function is the cosine and the derivative of the cosine function is the negative sine.

$$
\frac{d}{dx}(\sin \,x)=\cos \,x \tag{3.11}
$$

$$
\frac{d}{dx}(\cos \,x)=-\sin \,x \tag{3.12}
$$

Proof

Because the proofs for $\frac{d}{dx}(\sin \,x)=\cos \,x$ and $\frac{d}{dx}(\cos \,x)=-\sin \,x$ use similar techniques, we provide only the proof for $\frac{d}{dx}(\sin \,x)=\cos \,x.$ Before beginning, recall two important trigonometric limits we learned in Introduction to Limits:

$$
\lim_{h\to 0}\frac{\sin \,h}{h}=1\,\text{and}\,\lim_{h\to 0}\frac{\cos \,h-1}{h}=0.
$$

The graphs of $y=\frac{(\sin \,h)}{h}$ and $y=\frac{(\cos \,h-1)}{h}$ are shown in Figure 3.26.

Figure 3.26. These graphs show two important limits needed to establish the derivative formulas for the sine and cosine functions.

Chunk `4f4393949f6b4f55`, also answers, 3.5 Derivatives of Trigonometric Functions, formula

Key Concepts

- We can find the derivatives of sin x and cos x by using the definition of derivative and the limit formulas found earlier. The results are

$$ \frac{d}{dx}\,\sin \,x=\cos \,x\,\frac{d}{dx}\,\cos \,x=-\sin \,x. $$

- With these two formulas, we can determine the derivatives of all six basic trigonometric functions.

Key Equations

Table 3.17

Derivative of sine function | $\frac{d}{dx}(\sin \,x)=\cos \,x$
Derivative of cosine function | $\frac{d}{dx}(\cos \,x)=-\sin \,x$
Derivative of tangent function | $\frac{d}{dx}(\tan \,x)=\sec ^{2}x$
Derivative of cotangent function | $\frac{d}{dx}(\cot \,x)=-\csc ^{2}x$
Derivative of secant function | $\frac{d}{dx}(\sec \,x)=\sec \,x\,\tan \,x$
Derivative of cosecant function | $\frac{d}{dx}(\csc \,x)=-\csc \,x\,\cot \,x$

## Q9. How do I differentiate a composition of two functions, an outside function of an inside function?

Section: 3.6 The Chain Rule
Answer confidence: confident
Why the primary chunk: States the chain rule h'(x)=f'(g(x))g'(x).
Primary answer chunk: 39d70776fe389cff

Chunk `39d70776fe389cff`, primary, 3.6 The Chain Rule, theorem

$$
\lim_{x\to a}\frac{x^{3}-a^{3}}{x-a}=\frac{d}{dx}(x^{3})_{x=a}=3a^{2}.
$$

However, it might be a little more challenging to recognize that the first term is also a derivative. We can see this by letting $u=x^{3}$ and observing that as $x\to a,u\to a^{3}\text{:}$

$$
\begin{aligned}\lim_{x\to a}\frac{\sin \,(x^{3})-\sin \,(a^{3})}{x^{3}-a^{3}} & =\lim_{u\to a^{3}}\frac{\sin \,u-\sin \,(a^{3})}{u-a^{3}} \\ & =\frac{d}{du}(\sin \,u)_{u=a^{3}} \\ & =\cos \,(a^{3}).\end{aligned}
$$

Thus, $h'(a)=\cos (a^{3})\cdot 3a^{2}.$

In other words, if $h(x)=\sin \,(x^{3}),$ then $h'(x)=\cos \,(x^{3})\cdot 3x^{2}.$ Thus, if we think of $h(x)=\sin (x^{3})$ as the composition $(f\circ g)(x)=f(g(x))$ where $f(x)=$ sin $x$ and $g(x)=x^{3},$ then the derivative of $h(x)=\sin (x^{3})$ is the product of the derivative of $g(x)=x^{3}$ and the derivative of the function $f(x)=\sin \,x$ evaluated at the function $g(x)=x^{3}.$ At this point, we anticipate that for $h(x)=\sin \,(g(x)),$ it is quite likely that $h'(x)=\cos (g(x))g'(x).$ As we determined above, this is the case for $h(x)=\sin \,(x^{3}).$

Now that we have derived a special case of the chain rule, we state the general case and then apply it in a general form to other composite functions. An informal proof is provided at the end of the section.

Rule: The Chain Rule

Let $f$ and $g$ be functions. For all x in the domain of $g$ for which $g$ is differentiable at x and $f$ is differentiable at $g(x),$ the derivative of the composite function

$$
h(x)=(f\circ g)(x)=f(g(x))
$$

is given by

$$
h'(x)=f'(g(x))g'(x). \tag{3.17}
$$

Alternatively, if $y$ is a function of $u,$ and $u$ is a function of $x,$ then

$$
\frac{dy}{dx}=\frac{dy}{du}\cdot \frac{du}{dx}.
$$

Watch an animation of the chain rule.

Chunk `64c57f07d39d323c`, also answers, 3.6 The Chain Rule, formula

Key Concepts

- The chain rule allows us to differentiate compositions of two or more functions. It states that for $h(x)=f(g(x)),$

$$ h'(x)=f'(g(x))g'(x). $$

In Leibniz’s notation this rule takes the form

$$ \frac{dy}{dx}=\frac{dy}{du}\cdot \frac{du}{dx}. $$

- We can use the chain rule with other rules that we have learned, and we can derive formulas for some of them.
- The chain rule combines with the power rule to form a new rule:

$$ \text{If}\,h(x)=(g(x))^{n},\text{then}\,h'(x)=n(g(x))^{n-1}g'(x). $$

- When applied to the composition of three functions, the chain rule can be expressed as follows: If $h(x)=f(g(k(x))),$ then $h'(x)=f'(g(k(x))g'(k(x))k'(x).$

Key Equations

Table 3.18

The chain rule | $h'(x)=f'(g(x))g'(x)$
The power rule for functions | $h'(x)=n(g(x))^{n-1}g'(x)$

Chunk `2116c65186eea2ad`, also answers, 3.6 The Chain Rule, definition

The Chain Rule. chain rule: the chain rule defines the derivative of a composite function as the derivative of the outer function evaluated at the inner function times the derivative of the inner function

## Q10. How do I differentiate an equation that mixes x and y when y has not been solved for explicitly?

Section: 3.8 Implicit Differentiation
Answer confidence: unsure
Why the primary chunk: Gives the implicit-differentiation steps. Confirm the worked equation is not required.
Primary answer chunk: d26a7936a1e7c358

Chunk `d26a7936a1e7c358`, primary, 3.8 Implicit Differentiation, example

Problem-solving strategy: Implicit Differentiation

To perform implicit differentiation on an equation that defines a function $y$ implicitly in terms of a variable $x,$ use the following steps:

1. Take the derivative of both sides of the equation. Keep in mind that y is a function of x. Consequently, whereas $\frac{d}{dx}(\sin \,x)=\cos \,x,\frac{d}{dx}(\sin \,y)=\cos \,y\frac{dy}{dx}$ because we must use the chain rule to differentiate $\sin \,y$ with respect to $x.$
2. Rewrite the equation so that all terms containing $\frac{dy}{dx}$ are on the left and all terms that do not contain $\frac{dy}{dx}$ are on the right.
3. Factor out $\frac{dy}{dx}$ on the left.
4. Solve for $\frac{dy}{dx}$ by dividing both sides of the equation by an appropriate algebraic expression.

Example 3.68

Using Implicit Differentiation

Assuming that $y$ is defined implicitly by the equation $x^{2}+y^{2}=25,$ find $\frac{dy}{dx}.$

Solution

Follow the steps in the problem-solving strategy.

$$
\begin{aligned}\frac{d}{dx}(x^{2}+y^{2}) & = & \frac{d}{dx}(25) & & & \text{Step 1. Differentiate both sides of the equation.} \\ \frac{d}{dx}(x^{2})+\frac{d}{dx}(y^{2}) & = & 0 & & & \begin{matrix}\text{Step 1.1. Use the sum rule on the left.} \\ \text{On the right}\,\frac{d}{dx}(25)=0.\end{matrix} \\ 2x+2y\frac{dy}{dx} & = & 0 & & & \begin{matrix}\text{Step 1.2. Take the derivatives, so}\,\frac{d}{dx}(x^{2})=2x \\ \text{and}\,\frac{d}{dx}(y^{2})=2y\frac{dy}{dx}.\end{matrix} \\ 2y\frac{dy}{dx} & = & -2x & & & \begin{matrix}\text{Step 2. Keep the terms with}\,\frac{dy}{dx}\,\text{on the left.} \\ \text{Move the remaining terms to the right.}\end{matrix} \\ \frac{dy}{dx} & = & -\frac{x}{y} & & & \begin{matrix}\text{Step 4. Divide both sides of the equation by} \\ 2y.\,\text{(Step 3 does not apply in this case.)}\end{matrix}\end{aligned}
$$

Analysis
Note that the resulting expression for $\frac{dy}{dx}$ is in terms of both the independent variable $x$ and the dependent variable $y.$ Although in some cases it may be possible to express $\frac{dy}{dx}$ in terms of $x$ only, it is generally not possible to do so.

Chunk `d3dd88ef16ac1996`, also answers, 3.8 Implicit Differentiation, definition

Implicit Differentiation. implicit differentiation: is a technique for computing $\frac{dy}{dx}$ for a function defined by an equation, accomplished by differentiating both sides of the equation (remembering to treat the variable $y$ as a function) and solving for $\frac{dy}{dx}$

## Q11. What is the derivative of the natural logarithm?

Section: 3.9 Derivatives of Exponential and Logarithmic Functions
Also acceptable: 6.7 Integrals, Exponential Functions, and Logarithms
Answer confidence: confident
Why the primary chunk: States d/dx ln x = 1/x. The section opener does not.
Primary answer chunk: ce5386cff9ca7284

Chunk `ce5386cff9ca7284`, primary, 3.9 Derivatives of Exponential and Logarithmic Functions, example

Derivative of the Logarithmic Function

Now that we have the derivative of the natural exponential function, we can use implicit differentiation to find the derivative of its inverse, the natural logarithmic function.

Theorem: The Derivative of the Natural Logarithmic Function

If $x>0$ and $y=\ln \,x,$ then

$$
\frac{dy}{dx}=\frac{1}{x}. \tag{3.30}
$$

More generally, let $g(x)$ be a differentiable function. For all values of $x$ for which $g(x)>0,$ the derivative of $h(x)=\ln \,(g(x))$ is given by

$$
h'(x)=\frac{1}{g(x)}g'(x). \tag{3.31}
$$

Proof

If $x>0$ and $y=\ln \,x,$ then $e^{y}=x.$ Differentiating both sides of this equation results in the equation

$$
e^{y}\frac{dy}{dx}=1.
$$

Solving for $\frac{dy}{dx}$ yields

$$
\frac{dy}{dx}=\frac{1}{e^{y}}.
$$

Finally, we substitute $x=e^{y}$ to obtain

$$
\frac{dy}{dx}=\frac{1}{x}.
$$

We may also derive this result by applying the inverse function theorem, as follows. Since $y=g(x)=\ln \,x$ is the inverse of $f(x)=e^{x},$ by applying the inverse function theorem we have

$$
\frac{dy}{dx}=\frac{1}{f'(g(x))}=\frac{1}{e^{\ln \,x}}=\frac{1}{x}.
$$

Using this result and applying the chain rule to $h(x)=\ln \,(g(x))$ yields

$$
h'(x)=\frac{1}{g(x)}g'(x).
$$

□

The graph of $y=\ln \,x$ and its derivative $\frac{dy}{dx}=\frac{1}{x}$ are shown in Figure 3.35.

Figure 3.35. $\text{The function}\,y=\ln \,x$ is increasing on $(0,+\infty ).$ Its derivative $y'=\frac{1}{x}$ is greater than zero on $(0,+\infty ).$

Example 3.77

Taking a Derivative of a Natural Logarithm

Find the derivative of $f(x)=\ln \,(x^{3}+3x-4).$

Solution

Use Equation 3.31 directly.

$$
\begin{aligned}f'(x) & =\frac{1}{x^{3}+3x-4}\cdot (3x^{2}+3) & & & \text{Use}\,g(x)=x^{3}+3x-4\,\text{in}\,h'(x)=\frac{1}{g(x)}g'(x). \\ & =\frac{3x^{2}+3}{x^{3}+3x-4} & & & \text{Rewrite.}\end{aligned}
$$

## Q12. How do I solve a related-rates problem?

Section: 4.1 Related Rates
Answer confidence: unsure
Why the primary chunk: Key-concepts list of the related-rates steps. The examples are separate chunks.
Primary answer chunk: 53c4ec4177d46637

Chunk `53c4ec4177d46637`, primary, 4.1 Related Rates, prose

Key Concepts

- To solve a related rates problem, first draw a picture that illustrates the relationship between the two or more related quantities that are changing with respect to time.
- In terms of the quantities, state the information given and the rate to be found.
- Find an equation relating the quantities.
- Use differentiation, applying the chain rule as necessary, to find an equation that relates the rates.
- Be sure not to substitute a variable quantity for one of the variables until after finding an equation relating the rates.

Confirm these. They mention the topic, and the statement may be incomplete.

Unsure `08711696185dd5e3`, 4.1 Related Rates: Related Rates. related rates: are rates of change associated with two or more related quantities that are changing over time

## Q13. How do I approximate a function near a point by using the line that just grazes its graph?

Section: 4.2 Linear Approximations and Differentials
Answer confidence: confident
Why the primary chunk: Defines the tangent-line approximation L(x)=f(a)+f'(a)(x-a).
Primary answer chunk: ec2ae207e3db3980

Chunk `ec2ae207e3db3980`, primary, 4.2 Linear Approximations and Differentials, example

In general, for a differentiable function $f,$ the equation of the tangent line to $f$ at $x=a$ can be used to approximate $f(x)$ for $x$ near $a.$ Therefore, we can write

$$
f(x)\approx f(a)+f'(a)(x-a)\,\text{for}\,x\,\text{near}\,a.
$$

We call the linear function

$$
L(x)=f(a)+f'(a)(x-a) \tag{4.1}
$$

the linear approximation, or tangent line approximation, of $f$ at $x=a.$ This function $L$ is also known as the linearization of $f$ at $x=a.$

To show how useful the linear approximation can be, we look at how to find the linear approximation for $f(x)=\sqrt{x}$ at $x=9.$

Example 4.5

Linear Approximation of $\sqrt{x}$

Find the linear approximation of $f(x)=\sqrt{x}$ at $x=9$ and use the approximation to estimate $\sqrt{9.1}.$

Solution

Since we are looking for the linear approximation at $x=9,$ using Equation 4.1 we know the linear approximation is given by

$$
L(x)=f(9)+f'(9)(x-9).
$$

We need to find $f(9)$ and $f'(9).$

$$
\begin{aligned}f(x)=\sqrt{x} & \Rightarrow & f(9)=\sqrt{9}=3 \\ f'(x)=\frac{1}{2\sqrt{x}} & \Rightarrow & f'(9)=\frac{1}{2\sqrt{9}}=\frac{1}{6}\end{aligned}
$$

Therefore, the linear approximation is given by Figure 4.8.

$$
L(x)=3+\frac{1}{6}(x-9)
$$

Using the linear approximation, we can estimate $\sqrt{9.1}$ by writing

$$
\sqrt{9.1}=f(9.1)\approx L(9.1)=3+\frac{1}{6}(9.1-9)\approx 3.0167.
$$

The local linear approximation to $f(x)=\sqrt{x}$ at $x=9$ provides an approximation to $f$ for $x$ near 9.

Analysis
Using a calculator, the value of $\sqrt{9.1}$ to four decimal places is 3.0166. The value given by the linear approximation, 3.0167, is very close to the value obtained with a calculator, so it appears that using this linear approximation is a good way to estimate $\sqrt{x},$ at least for $x$ near $9.$ At the same time, it may seem odd to use a linear approximation when we can just push a few buttons on a calculator to evaluate $\sqrt{9.1}.$ However, how does the calculator evaluate $\sqrt{9.1}?$ The calculator uses an approximation! In fact, calculators and computers use approximations all the time to evaluate mathematical expressions; they just use higher-degree approximations.

Chunk `767709564eb668a5`, also answers, 4.2 Linear Approximations and Differentials, definition

Linear Approximations and Differentials. linear approximation: the linear function $L(x)=f(a)+f'(a)(x-a)$ is the linear approximation of $f$ at $x=a$

Chunk `823e40bd5f562aee`, also answers, 4.2 Linear Approximations and Differentials, formula

Key Concepts

- A differentiable function $y=f(x)$ can be approximated at $a$ by the linear function

$$ L(x)=f(a)+f'(a)(x-a). $$

- For a function $y=f(x),$ if $x$ changes from $a$ to $a+dx,$ then

$$ dy=f'(x)dx $$

is an approximation for the change in $y.$ The actual change in $y$ is

$$ \Delta y=f(a+dx)-f(a). $$

- A measurement error $dx$ can lead to an error in a calculated quantity $f(x).$ The error in the calculated quantity is known as the propagated error. The propagated error can be estimated by

$$ dy\approx f'(x)dx. $$

- To estimate the relative error of a particular quantity $q,$ we estimate $\frac{\Delta q}{q}.$

Key Equations

Table 4.1

Linear approximation | $L(x)=f(a)+f'(a)(x-a)$
A differential | $dy=f'(x)dx.$

## Q14. What is the formula for the linear approximation of f at x = a?

Section: 4.2 Linear Approximations and Differentials
Answer confidence: confident
Why the primary chunk: Same chunk writes the linearization formula, Equation 4.1.
Primary answer chunk: ec2ae207e3db3980

Chunk `ec2ae207e3db3980`, primary, 4.2 Linear Approximations and Differentials, example

In general, for a differentiable function $f,$ the equation of the tangent line to $f$ at $x=a$ can be used to approximate $f(x)$ for $x$ near $a.$ Therefore, we can write

$$
f(x)\approx f(a)+f'(a)(x-a)\,\text{for}\,x\,\text{near}\,a.
$$

We call the linear function

$$
L(x)=f(a)+f'(a)(x-a) \tag{4.1}
$$

the linear approximation, or tangent line approximation, of $f$ at $x=a.$ This function $L$ is also known as the linearization of $f$ at $x=a.$

To show how useful the linear approximation can be, we look at how to find the linear approximation for $f(x)=\sqrt{x}$ at $x=9.$

Example 4.5

Linear Approximation of $\sqrt{x}$

Find the linear approximation of $f(x)=\sqrt{x}$ at $x=9$ and use the approximation to estimate $\sqrt{9.1}.$

Solution

Since we are looking for the linear approximation at $x=9,$ using Equation 4.1 we know the linear approximation is given by

$$
L(x)=f(9)+f'(9)(x-9).
$$

We need to find $f(9)$ and $f'(9).$

$$
\begin{aligned}f(x)=\sqrt{x} & \Rightarrow & f(9)=\sqrt{9}=3 \\ f'(x)=\frac{1}{2\sqrt{x}} & \Rightarrow & f'(9)=\frac{1}{2\sqrt{9}}=\frac{1}{6}\end{aligned}
$$

Therefore, the linear approximation is given by Figure 4.8.

$$
L(x)=3+\frac{1}{6}(x-9)
$$

Using the linear approximation, we can estimate $\sqrt{9.1}$ by writing

$$
\sqrt{9.1}=f(9.1)\approx L(9.1)=3+\frac{1}{6}(9.1-9)\approx 3.0167.
$$

The local linear approximation to $f(x)=\sqrt{x}$ at $x=9$ provides an approximation to $f$ for $x$ near 9.

Analysis
Using a calculator, the value of $\sqrt{9.1}$ to four decimal places is 3.0166. The value given by the linear approximation, 3.0167, is very close to the value obtained with a calculator, so it appears that using this linear approximation is a good way to estimate $\sqrt{x},$ at least for $x$ near $9.$ At the same time, it may seem odd to use a linear approximation when we can just push a few buttons on a calculator to evaluate $\sqrt{9.1}.$ However, how does the calculator evaluate $\sqrt{9.1}?$ The calculator uses an approximation! In fact, calculators and computers use approximations all the time to evaluate mathematical expressions; they just use higher-degree approximations.

Chunk `767709564eb668a5`, also answers, 4.2 Linear Approximations and Differentials, definition

Linear Approximations and Differentials. linear approximation: the linear function $L(x)=f(a)+f'(a)(x-a)$ is the linear approximation of $f$ at $x=a$

Chunk `823e40bd5f562aee`, also answers, 4.2 Linear Approximations and Differentials, formula

Key Concepts

- A differentiable function $y=f(x)$ can be approximated at $a$ by the linear function

$$ L(x)=f(a)+f'(a)(x-a). $$

- For a function $y=f(x),$ if $x$ changes from $a$ to $a+dx,$ then

$$ dy=f'(x)dx $$

is an approximation for the change in $y.$ The actual change in $y$ is

$$ \Delta y=f(a+dx)-f(a). $$

- A measurement error $dx$ can lead to an error in a calculated quantity $f(x).$ The error in the calculated quantity is known as the propagated error. The propagated error can be estimated by

$$ dy\approx f'(x)dx. $$

- To estimate the relative error of a particular quantity $q,$ we estimate $\frac{\Delta q}{q}.$

Key Equations

Table 4.1

Linear approximation | $L(x)=f(a)+f'(a)(x-a)$
A differential | $dy=f'(x)dx.$

## Q15. What is a critical point of a function?

Section: 4.3 Maxima and Minima
Also acceptable: 4.5 Derivatives and the Shape of a Graph
Answer confidence: confident
Why the primary chunk: Defines a critical number as a place where f'(c) is zero or undefined.
Primary answer chunk: 76f338071c8a2544

Chunk `76f338071c8a2544`, primary, 4.3 Maxima and Minima, theorem

Local Extrema and Critical Points

Consider the function $f$ shown in Figure 4.14. The graph can be described as two mountains with a valley in the middle. The absolute maximum value of the function occurs at the higher peak, at $x=2.$ However, $x=0$ is also a point of interest. Although $f(0)$ is not the largest value of $f,$ the value $f(0)$ is larger than $f(x)$ for all $x$ near 0. We say $f$ has a local maximum at $x=0.$ Similarly, the function $f$ does not have an absolute minimum, but it does have a local minimum at $x=1$ because $f(1)$ is less than $f(x)$ for $x$ near 1.

Figure 4.14. This function $f$ has two local maxima and one local minimum. The local maximum at $x=2$ is also the absolute maximum.

A function $f$ has a local maximum at $c$ if there exists an open interval $I$ containing $c$ such that $I$ is contained in the domain of $f$ and $f(c)\ge f(x)$ for all $x\in I.$ A function $f$ has a local minimum at $c$ if there exists an open interval $I$ containing $c$ such that $I$ is contained in the domain of $f$ and $f(c)\le f(x)$ for all $x\in I.$ A function $f$ has a local extremum at $c$ if $f$ has a local maximum at $c$ or $f$ has a local minimum at $c.$

Note that if $f$ has an absolute extremum at $c$ and $f$ is defined over an interval containing $c,$ then $f(c)$ is also considered a local extremum. If an absolute extremum for a function $f$ occurs at an endpoint, we do not consider that to be a local extremum, but instead refer to that as an endpoint extremum.

Given the graph of a function $f,$ it is sometimes easy to see where a local maximum or local minimum occurs. However, it is not always easy to see since the interesting features on the graph of a function may not be visible because they occur at a very small scale. Also, we may not have a graph of the function. In these cases, how can we use a formula for a function to determine where these extrema occur?

To answer this question, let’s look at Figure 4.14 again. The local extrema occur at $x=0,$ $x=1,$ and $x=2.$ Notice that at $x=0$ and $x=1,$ the derivative $f'(x)=0.$ At $x=2,$ the derivative $f'(x)$ does not exist, since the function $f$ has a corner there. In fact, if $f$ has a local extremum at a point $x=c,$ the derivative $f'(c)$ must satisfy one of the following conditions: either $f'(c)=0$ or $f'(c)$ is undefined. Such a value $c$ is known as a critical number and it is important in finding extreme values for functions.

Let $c$ be an interior point in the domain of $f.$ We say that $c$ is a critical number of $f$ if $f'(c)=0$ or $f'(c)$ is undefined. We call the point $(c,f(c))$ a critical point of $f$. Note that these two terms are often used interchangeably in this text and elsewhere.

As mentioned earlier, if $f$ has a local extremum at a point $x=c,$ then $c$ must be a critical number of $f.$ This fact is known as Fermat’s theorem.

Theorem: Fermat's Theorem

If $f$ has a local extremum at $c$ and $f$ is differentiable at $c,$ then $f'(c)=0.$

Proof

Chunk `3f0878ada6f2e206`, also answers, 4.3 Maxima and Minima, definition

Maxima and Minima. critical number: if $f'(c)=0$ or $f'(c)$ is undefined, we say that $c$ is a critical number of $f$

Chunk `19935c55a69ce0af`, also answers, 4.3 Maxima and Minima, definition

Maxima and Minima. critical point: the point $(c,f(c))$ a critical point of $f$

## Q16. State the Mean Value Theorem.

Section: 4.4 The Mean Value Theorem
Answer confidence: confident
Why the primary chunk: States f'(c)=(f(b)-f(a))/(b-a).
Primary answer chunk: 554d69f705938780

Chunk `554d69f705938780`, primary, 4.4 The Mean Value Theorem, theorem

The Mean Value Theorem and Its Meaning

Rolle’s theorem is a special case of the Mean Value Theorem. In Rolle’s theorem, we consider differentiable functions $f$ defined on a closed interval $[a,b]$ with $f(a)=f(b)$. The Mean Value Theorem generalizes Rolle’s theorem by considering functions that do not necessarily have equal value at the endpoints. Consequently, we can view the Mean Value Theorem as a slanted version of Rolle’s theorem (Figure 4.25). The Mean Value Theorem states that if $f$ is continuous over the closed interval $[a,b]$ and differentiable over the open interval $(a,b),$ then there exists a point $c\in (a,b)$ such that the tangent line to the graph of $f$ at $c$ is parallel to the secant line connecting $(a,f(a))$ and $(b,f(b)).$

Figure 4.25. The Mean Value Theorem says that for a function that meets its conditions, at some point the tangent line has the same slope as the secant line between the ends. For this function, there are two values $c_{1}$ and $c_{2}$ such that the tangent line to $f$ at $c_{1}$ and $c_{2}$ has the same slope as the secant line.

Theorem: Mean Value Theorem

Let $f$ be continuous over the closed interval $[a,b]$ and differentiable over the open interval $(a,b).$ Then, there exists at least one point $c\in (a,b)$ such that

$$
f'(c)=\frac{f(b)-f(a)}{b-a}.
$$

Proof

The proof follows from Rolle’s theorem by introducing an appropriate function that satisfies the criteria of Rolle’s theorem. Consider the line connecting $(a,f(a))$ and $(b,f(b)).$ Since the slope of that line is

$$
\frac{f(b)-f(a)}{b-a}
$$

and the line passes through the point $(a,f(a)),$ the equation of that line can be written as

$$
y=\frac{f(b)-f(a)}{b-a}(x-a)+f(a).
$$

Let $g(x)$ denote the vertical difference between the point $(x,f(x))$ and the point $(x,y)$ on that line. Therefore,

$$
g(x)=f(x)-[\frac{f(b)-f(a)}{b-a}(x-a)+f(a)].
$$

Figure 4.26. The value $g(x)$ is the vertical difference between the point $(x,f(x))$ and the point $(x,y)$ on the secant line connecting $(a,f(a))$ and $(b,f(b)).$

Since the graph of $f$ intersects the secant line when $x=a$ and $x=b,$ we see that $g(a)=0=g(b).$ Since $f$ is a differentiable function over $(a,b),$ $g$ is also a differentiable function over $(a,b).$ Furthermore, since $f$ is continuous over $[a,b],$ $g$ is also continuous over $[a,b].$ Therefore, $g$ satisfies the criteria of Rolle’s theorem. Consequently, there exists a point $c\in (a,b)$ such that $g'(c)=0.$ Since

$$
g'(x)=f'(x)-\frac{f(b)-f(a)}{b-a},
$$

we see that

Chunk `ee2b6a84cc31a0d4`, also answers, 4.4 The Mean Value Theorem, definition

The Mean Value Theorem. mean value theorem: if $f$ is continuous over $[a,b]$ and differentiable over $(a,b),$ then there exists $c\in (a,b)$ such that

$$
f'(c)=\frac{f(b)-f(a)}{b-a}
$$

## Q17. How can I tell from the second derivative where a graph bends upward?

Section: 4.5 Derivatives and the Shape of a Graph
Answer confidence: confident
Why the primary chunk: Says the graph is concave up when f''(x)>0.
Primary answer chunk: b44ca09da04e4f19

Chunk `b44ca09da04e4f19`, primary, 4.5 Derivatives and the Shape of a Graph, theorem

Concavity and Points of Inflection

We now know how to determine where a function is increasing or decreasing. However, there is another issue to consider regarding the shape of the graph of a function. If the graph curves, does it curve upward or curve downward? This notion is called the concavity of the function.

Figure 4.34(a) shows a function $f$ with a graph that curves upward. As $x$ increases, the slope of the tangent line increases. Thus, since the derivative increases as $x$ increases, $f'$ is an increasing function. We say this function $f$ is concave up. Figure 4.34(b) shows a function $f$ that curves downward. As $x$ increases, the slope of the tangent line decreases. Since the derivative decreases as $x$ increases, $f'$ is a decreasing function. We say this function $f$ is concave down.

Let $f$ be a function that is differentiable over an open interval $I.$ If $f'$ is increasing over $I,$ we say $f$ is concave up over $I.$ If $f'$ is decreasing over $I,$ we say $f$ is concave down over $I.$

Figure 4.34. (a), (c) Since $f'$ is increasing over the interval $(a,b),$ we say $f$ is concave up over $(a,b).$ (b), (d) Since $f'$ is decreasing over the interval $(a,b),$ we say $f$ is concave down over $(a,b).$

In general, without having the graph of a function $f,$ how can we determine its concavity? By definition, a function $f$ is concave up if $f'$ is increasing. From Corollary $3,$ we know that if $f'$ is a differentiable function, then $f'$ is increasing if its derivative $f''(x)>0.$ Therefore, a function $f$ that is twice differentiable is concave up when $f''(x)>0.$ Similarly, a function $f$ is concave down if $f'$ is decreasing. We know that a differentiable function $f'$ is decreasing if its derivative $f''(x)<0.$ Therefore, a twice-differentiable function $f$ is concave down when $f''(x)<0.$ Applying this logic is known as the concavity test.

Theorem: Test for Concavity

Let $f$ be a function that is twice differentiable over an interval $I.$

1. If $f''(x)>0$ for all $x\in I,$ then $f$ is concave up over $I.$
2. If $f''(x)<0$ for all $x\in I,$ then $f$ is concave down over $I.$

Chunk `f0148349783174d0`, also answers, 4.5 Derivatives and the Shape of a Graph, definition

Derivatives and the Shape of a Graph. concavity test: suppose $f$ is twice differentiable over an interval $I;$ if $f''>0$ over $I,$ then $f$ is concave up over $I;$ if $f''<0$ over $I,$ then $f$ is concave down over $I$

## Q18. What is a horizontal asymptote?

Section: 4.6 Limits at Infinity and Asymptotes
Also acceptable: 1.2 Basic Classes of Functions
Answer confidence: confident
Why the primary chunk: Defines the horizontal asymptote y=L from the limit at infinity.
Primary answer chunk: 96f27a6f0d7bc595

Chunk `96f27a6f0d7bc595`, primary, 4.6 Limits at Infinity and Asymptotes, prose

(Informal) If the values of $f(x)$ become arbitrarily close to $L$ as $x$ becomes sufficiently large, we say the function $f$ has a limit at infinity and write

$$
\lim_{x\to \infty }f(x)=L.
$$

If the values of $f(x)$ becomes arbitrarily close to $L$ for $x<0$ as $|x|$ becomes sufficiently large, we say that the function $f$ has a limit at negative infinity and write

$$
\lim_{x\to -\infty }f(x)=L.
$$

If the values $f(x)$ are getting arbitrarily close to some finite value $L$ as $x\to \infty$ or $x\to -\infty,$ the graph of $f$ approaches the line $y=L.$ In that case, the line $y=L$ is a horizontal asymptote of $f$ (Figure 4.41). For example, for the function $f(x)=\frac{1}{x},$ since $\lim_{x\to \infty }f(x)=0,$ the line $y=0$ is a horizontal asymptote of $f(x)=\frac{1}{x}.$

If $\lim_{x\to \infty }f(x)=L$ or $\lim_{x\to -\infty }f(x)=L,$ we say the line $y=L$ is a horizontal asymptote of $f.$

Figure 4.41. (a) As $x\to \infty,$ the values of $f$ are getting arbitrarily close to $L.$ The line $y=L$ is a horizontal asymptote of $f.$ (b) As $x\to -\infty,$ the values of $f$ are getting arbitrarily close to $M.$ The line $y=M$ is a horizontal asymptote of $f.$

A function cannot cross a vertical asymptote because the graph must approach infinity (or $-\infty )$ from at least one direction as $x$ approaches the vertical asymptote. However, a function may cross a horizontal asymptote. In fact, a function may cross a horizontal asymptote an unlimited number of times. For example, the function $f(x)=\frac{(\cos \,x)}{x}+1$ shown in Figure 4.42 intersects the horizontal asymptote $y=1$ an infinite number of times as it oscillates around the asymptote with ever-decreasing amplitude.

Figure 4.42. The graph of $f(x)=(\cos \,x)\text{/}x+1$ crosses its horizontal asymptote $y=1$ an infinite number of times.

The algebraic limit laws and squeeze theorem we introduced in Introduction to Limits also apply to limits at infinity. We illustrate how to use these laws to compute several limits at infinity.

Chunk `75eaf8b17c600831`, also answers, 4.6 Limits at Infinity and Asymptotes, definition

Limits at Infinity and Asymptotes. horizontal asymptote: if $\lim_{x\to \infty }f(x)=L$ or $\lim_{x\to -\infty }f(x)=L,$ then $y=L$ is a horizontal asymptote of $f$

## Q19. How do I set up an applied optimization problem?

Section: 4.7 Applied Optimization Problems
Answer confidence: unsure
Why the primary chunk: Problem-solving strategy for optimization. Confirm this chunk, not only the examples, is the procedure.
Primary answer chunk: 65a079a3c48f7090

Chunk `65a079a3c48f7090`, primary, 4.7 Applied Optimization Problems, prose

Now let’s look at a general strategy for solving optimization problems similar to Example 4.32.

Problem-solving strategy: Solving Optimization Problems

1. Introduce all variables. If applicable, draw a figure and label all variables.
2. Determine which quantity is to be maximized or minimized, and for what range of values of the other variables (if this can be determined at this time).
3. Write a formula for the quantity to be maximized or minimized in terms of the variables. This formula may involve more than one variable.
4. Write any equations relating the independent variables in the formula from step $3.$ Use these equations to write the quantity to be maximized or minimized as a function of one variable.
5. Identify the domain of consideration for the function in step $4$ based on the physical problem to be solved.
6. Locate the maximum or minimum value of the function from step $4.$ This step typically involves looking for critical points and evaluating a function at endpoints.

Now let’s apply this strategy to maximize the volume of an open-top box given a constraint on the amount of material to be used.

Chunk `310b52d38fab52ec`, also answers, 4.7 Applied Optimization Problems, prose

Key Concepts

- To solve an optimization problem, begin by drawing a picture and introducing variables.
- Find an equation relating the variables.
- Find a function of one variable to describe the quantity that is to be minimized or maximized.
- Look for critical points to locate local extrema.

## Q20. State L'Hopital's rule for a limit that gives an indeterminate form.

Section: 4.8 L'Hôpital's Rule
Answer confidence: confident
Why the primary chunk: States L'Hopital's rule for the 0/0 case.
Primary answer chunk: 6aef92626ebd05ae

Chunk `6aef92626ebd05ae`, primary, 4.8 L'Hôpital's Rule, theorem

$$
\frac{f(x)}{g(x)}\approx \frac{f(a)+f'(a)(x-a)}{g(a)+g'(a)(x-a)}.
$$

Figure 4.71. If $\lim_{x\to a}f(x)=\lim_{x\to a}g(x),$ then the ratio $f(x)\text{/}g(x)$ is approximately equal to the ratio of their linear approximations near $a.$

Since $f$ is differentiable at $a,$ then $f$ is continuous at $a,$ and therefore $f(a)=\lim_{x\to a}f(x)=0.$ Similarly, $g(a)=\lim_{x\to a}g(x)=0.$ If we also assume that $f'$ and $g'$ are continuous at $x=a,$ then $f'(a)=\lim_{x\to a}f'(x)$ and $g'(a)=\lim_{x\to a}g'(x).$ Using these ideas, we conclude that

$$
\lim_{x\to a}\frac{f(x)}{g(x)}=\lim_{x\to a}\frac{f'(x)(x-a)}{g'(x)(x-a)}=\lim_{x\to a}\frac{f'(x)}{g'(x)}.
$$

Note that the assumption that $f'$ and $g'$ are continuous at $a$ and $g'(a)\ne 0$ can be loosened. We state L’Hôpital’s rule formally for the indeterminate form $\frac{0}{0}.$ Also note that the notation $\frac{0}{0}$ does not mean we are actually dividing zero by zero. Rather, we are using the notation $\frac{0}{0}$ to represent a quotient of limits, each of which is zero.

Theorem: L'Hôpital's Rule (0/0 Case)

Suppose $f$ and $g$ are differentiable functions over an open interval containing $a,$ except possibly at $a.$ If $\lim_{x\to a}f(x)=0$ and $\lim_{x\to a}g(x)=0,$ then

$$
\lim_{x\to a}\frac{f(x)}{g(x)}=\lim_{x\to a}\frac{f'(x)}{g'(x)},
$$

assuming the limit on the right exists or is $\infty$ or $-\infty.$ This result also holds if we are considering one-sided limits, or if $a=\infty \,\text{and}\,-\infty.$

Proof

Chunk `f8aecfc3a13cad96`, also answers, 4.8 L'Hôpital's Rule, definition

L'Hôpital's Rule. L’Hôpital’s rule: if $f$ and $g$ are differentiable functions over an interval $a,$ except possibly at $a,$ and $\lim_{x\to a}f(x)=0=\lim_{x\to a}g(x)$ or $\lim_{x\to a}f(x)$ and $\lim_{x\to a}g(x)$ are infinite, then $\lim_{x\to a}\frac{f(x)}{g(x)}=\lim_{x\to a}\frac{f'(x)}{g'(x)},$ assuming the limit on the right exists or is $\infty$ or $-\infty$

## Q21. How can I approximate a root by repeatedly following the tangent line down to the x-axis?

Section: 4.9 Newton's Method
Answer confidence: unsure
Why the primary chunk: Derives the next Newton iterate from the tangent line. Confirm the solved formula for x1 is in this chunk.
Primary answer chunk: c2f718a52be5e25d

Chunk `c2f718a52be5e25d`, primary, 4.9 Newton's Method, prose

Now let’s look at how to calculate the approximations $x_{0},x_{1},x_{2}\ldots.$ If $x_{0}$ is our first approximation, the approximation $x_{1}$ is defined by letting $(x_{1},0)$ be the $x$ -intercept of the tangent line to $f$ at $x_{0}.$ The equation of this tangent line is given by

$$
y=f(x_{0})+f'(x_{0})(x-x_{0}).
$$

Therefore, $x_{1}$ must satisfy

$$
f(x_{0})+f'(x_{0})(x_{1}-x_{0})=0.
$$

Solving this equation for $x_{1},$ we conclude that

$$
x_{1}=x_{0}-\frac{f(x_{0})}{f'(x_{0})}.
$$

Similarly, the point $(x_{2},0)$ is the $x$ -intercept of the tangent line to $f$ at $x_{1}.$ Therefore, $x_{2}$ satisfies the equation

$$
x_{2}=x_{1}-\frac{f(x_{1})}{f'(x_{1})}.
$$

In general, for $n>0,x_{n}$ satisfies

$$
x_{n}=x_{n-1}-\frac{f(x_{n-1})}{f'(x_{n-1})}. \tag{4.12}
$$

Next we see how to make use of this technique to approximate the root of the polynomial $f(x)=x^{3}-3x+1.$

Chunk `c9dde39420c26771`, also answers, 4.9 Newton's Method, definition

Newton's Method. Newton’s method: method for approximating roots of $f(x)=0;$ using an initial guess $x_{0};$ each subsequent approximation is defined by the equation $x_{n}=x_{n-1}-\frac{f(x_{n-1})}{f'(x_{n-1})}$

## Q22. What is an antiderivative?

Section: 4.10 Antiderivatives
Answer confidence: confident
Why the primary chunk: States that antiderivatives of f differ by a constant.
Primary answer chunk: 2ffc64bd96f36fdb

Chunk `2ffc64bd96f36fdb`, primary, 4.10 Antiderivatives, example

Theorem: General Form of an Antiderivative

Let $F$ be an antiderivative of $f$ over an interval $I.$ Then,

1. for each constant $C,$ the function $F(x)+C$ is also an antiderivative of $f$ over $I;$
2. if $G$ is an antiderivative of $f$ over $I,$ there is a constant $C$ for which $G(x)=F(x)+C$ over $I.$

In other words, the most general form of the antiderivative of $f$ over $I$ is $F(x)+C.$

We use this fact and our knowledge of derivatives to find all the antiderivatives for several functions.

Example 4.50

Finding Antiderivatives

For each of the following functions, find all antiderivatives.

1. $f(x)=3x^{2}$
2. $f(x)=\frac{1}{x}$
3. $f(x)=\cos \,x$
4. $f(x)=e^{x}$

Solution

1. Because $$ \frac{d}{dx}(x^{3})=3x^{2} $$ then $F(x)=x^{3}$ is an antiderivative of $3x^{2}.$ Therefore, every antiderivative of $3x^{2}$ is of the form $x^{3}+C$ for some constant $C,$ and every function of the form $x^{3}+C$ is an antiderivative of $3x^{2}.$
2. Let $f(x)=\ln |x|.$ For $x>0,f(x)=\ln (x)$ and $$ \frac{d}{dx}(\ln \,x)=\frac{1}{x}. $$ For $x<0,f(x)=\ln (-x)$ and $$ \frac{d}{dx}(\ln (-x))=-\frac{1}{-x}=\frac{1}{x}. $$ Therefore, $$ \frac{d}{dx}(\ln |x|)=\frac{1}{x}. $$ Thus, $F(x)=\ln |x|$ is an antiderivative of $\frac{1}{x}.$ Therefore, every antiderivative of $\frac{1}{x}$ is of the form $\ln |x|+C$ for some constant $C$ and every function of the form $\ln |x|+C$ is an antiderivative of $\frac{1}{x}.$
3. We have $$ \frac{d}{dx}(\sin \,x)=\cos \,x, $$ so $F(x)=\sin \,x$ is an antiderivative of $\cos \,x.$ Therefore, every antiderivative of $\cos \,x$ is of the form $\sin \,x+C$ for some constant $C$ and every function of the form $\sin \,x+C$ is an antiderivative of $\cos \,x.$
4. Since $$ \frac{d}{dx}(e^{x})=e^{x}, $$ then $F(x)=e^{x}$ is an antiderivative of $e^{x}.$ Therefore, every antiderivative of $e^{x}$ is of the form $e^{x}+C$ for some constant $C$ and every function of the form $e^{x}+C$ is an antiderivative of $e^{x}.$

Chunk `2faffa972ef73453`, also answers, 4.10 Antiderivatives, definition

Antiderivatives. antiderivative: a function $F$ such that $F'(x)=f(x)$ for all $x$ in the domain of $f$ is an antiderivative of $f$

Chunk `37292c2d730f082d`, also answers, 4.10 Antiderivatives, prose

Key Concepts

- If $F$ is an antiderivative of $f,$ then every antiderivative of $f$ is of the form $F(x)+C$ for some constant $C.$
- Solving the initial-value problem

$$ \frac{dy}{dx}=f(x),y(x_{0})=y_{0} $$

requires us first to find the set of antiderivatives of $f$ and then to look for the particular antiderivative that also satisfies the initial condition.

## Q23. How do Riemann sums use rectangles to estimate the area under a curve?

Section: 5.1 Approximating Areas
Also acceptable: 5.2 The Definite Integral
Answer confidence: unsure
Why the primary chunk: Explains forming Riemann sums from rectangles. The limit definition may continue in the next chunk.
Primary answer chunk: fd2af5ae5cac24e8

Chunk `fd2af5ae5cac24e8`, primary, 5.1 Approximating Areas, prose

Dividing the region over the interval $[0,2]$ into eight rectangles results in $\Delta x=\frac{2-0}{8}=0.25.$ The graph is shown in Figure 5.12. The area is

$$
\begin{aligned}R_{8} & =f(0.25)(0.25)+f(0.5)(0.25)+f(0.75)(0.25)+f(1)(0.25) \\ & \,+f(1.25)(0.25)+f(1.5)(0.25)+f(1.75)(0.25)+f(2)(0.25) \\ & =8.25.\end{aligned}
$$

Figure 5.12. Here we use right-endpoint approximation for a region divided into eight equal subintervals.

Last, the right-endpoint approximation with $n=32$ is close to the actual area (Figure 5.13). The area is approximately

$$
\begin{aligned}R_{32} & =f(0.0625)(0.0625)+f(0.125)(0.0625)+f(0.1875)(0.0625)+\cdots +f(2)(0.0625) \\ & =8.0625.\end{aligned}
$$

Figure 5.13. The region is divided into 32 equal subintervals for a right-endpoint approximation.

Based on these figures and calculations, it appears we are on the right track; the rectangles appear to approximate the area under the curve better as n gets larger. Furthermore, as n increases, both the left-endpoint and right-endpoint approximations appear to approach an area of 8 square units. Table 5.1 shows a numerical comparison of the left- and right-endpoint methods. The idea that the approximations of the area under the curve get better and better as n gets larger and larger is very important, and we now explore this idea in more detail.

Table 5.1. Converging Values of Left- and Right-Endpoint Approximations as n Increases

Values of n | Approximate Area Ln | Approximate Area Rn
$n=4$ | 7.5 | 8.5
$n=8$ | 7.75 | 8.25
$n=32$ | 7.94 | 8.06

Forming Riemann Sums

So far we have been using rectangles to approximate the area under a curve. The heights of these rectangles have been determined by evaluating the function at either the right or left endpoints of the subinterval $[x_{i-1},x_{i}].$ In reality, there is no reason to restrict evaluation of the function to one of these two points only. We could evaluate the function at any point $x_{i}^{*}$ in the subinterval $[x_{i-1},x_{i}],$ and use $f(x_{i}^{*})$ as the height of our rectangle. This gives us an estimate for the area of the form

$$
A\approx \sum_{i=1}^{n}f(x_{i}^{*})\Delta x.
$$

A sum of this form is called a Riemann sum, named for the 19th-century mathematician Bernhard Riemann, who developed the idea.

Chunk `a677a131f0ab65dd`, also answers, 5.1 Approximating Areas, definition

Approximating Areas. riemann sum: an estimate of the area under the curve of the form $A\approx \sum_{i=1}^{n}f(x_{i}^{*})\Delta x$

## Q24. What is a definite integral?

Section: 5.2 The Definite Integral
Answer confidence: confident
Why the primary chunk: Defines the definite integral as the limit of Riemann sums, Equation 5.8.
Primary answer chunk: 503a845ccc4bf767

Chunk `503a845ccc4bf767`, primary, 5.2 The Definite Integral, prose

Learning objectives

- State the definition of the definite integral.
- Explain the terms integrand, limits of integration, and variable of integration.
- Explain when a function is integrable.
- Describe the relationship between the definite integral and net area.
- Use geometry and the properties of definite integrals to evaluate them.
- Calculate the average value of a function.

In the preceding section we defined the area under a curve in terms of Riemann sums:

$$
A=\lim_{n\to \infty }\sum_{i=1}^{n}f(x_{i}^{*})\Delta x.
$$

However, this definition came with restrictions. We required $f(x)$ to be continuous and nonnegative. Unfortunately, real-world problems don’t always meet these restrictions. In this section, we look at how to apply the concept of the area under the curve to a broader set of functions through the use of the definite integral.

Definition and Notation

The definite integral generalizes the concept of the area under a curve. We lift the requirements that $f(x)$ be continuous and nonnegative, and define the definite integral as follows.

If $f(x)$ is a function defined on an interval $[a,b],$ the definite integral of f from a to b is given by

$$
\int _{a}^{b}f(x)dx=\lim_{n\to \infty }\sum_{i=1}^{n}f(x_{i}^{*})\Delta x, \tag{5.8}
$$

provided the limit exists. If this limit exists, the function $f(x)$ is said to be integrable on $[a,b],$ or is an integrable function.

The integral symbol in the previous definition should look familiar. We have seen similar notation in the chapter on Applications of Derivatives, where we used the indefinite integral symbol (without the a and b above and below) to represent an antiderivative. Although the notation for indefinite integrals may look similar to the notation for a definite integral, they are not the same. A definite integral is a number. An indefinite integral is a family of functions. Later in this chapter we examine how these concepts are related. However, close attention should always be paid to notation so we know whether we’re working with a definite integral or an indefinite integral.

Integral notation goes back to the late seventeenth century and is one of the contributions of Gottfried Wilhelm Leibniz, who is often considered to be the codiscoverer of calculus, along with Isaac Newton. The integration symbol ∫ is an elongated S, suggesting sigma or summation. On a definite integral, above and below the summation symbol are the boundaries of the interval, $[a,b].$ The numbers a and b are x-values and are called the limits of integration; specifically, a is the lower limit and b is the upper limit. To clarify, we are using the word limit in two different ways in the context of the definite integral. First, we talk about the limit of a sum as $n\to \infty.$ Second, the boundaries of the region are called the limits of integration.

We call the function $f(x)$ the integrand, and the dx indicates that $f(x)$ is a function with respect to x, called the variable of integration. Note that, like the index in a sum, the variable of integration is a dummy variable, and has no impact on the computation of the integral. We could use any variable we like as the variable of integration:

$$
\int _{a}^{b}f(x)dx=\int _{a}^{b}f(t)dt=\int _{a}^{b}f(u)du
$$

Previously, we discussed the fact that if $f(x)$ is continuous on $[a,b],$ then the limit $\lim_{n\to \infty }\sum_{i=1}^{n}f(x_{i}^{*})\Delta x$ exists and is unique. This leads to the following theorem, which we state without proof.

Chunk `abc416a531683bc7`, also answers, 5.2 The Definite Integral, definition

The Definite Integral. definite integral: a primary operation of calculus; the area between the curve and the x-axis over a given interval is a definite integral

## Q25. Why does differentiating an accumulated area under a curve give back the original function?

Section: 5.3 The Fundamental Theorem of Calculus
Answer confidence: confident
Why the primary chunk: Fundamental Theorem part 1: if F is the integral of f from a to x, then F'(x)=f(x).
Primary answer chunk: 2607401516a10729

Chunk `2607401516a10729`, primary, 5.3 The Fundamental Theorem of Calculus, theorem

Fundamental Theorem of Calculus Part 1: Integrals and Antiderivatives

As mentioned earlier, the Fundamental Theorem of Calculus is an extremely powerful theorem that establishes the relationship between differentiation and integration, and gives us a way to evaluate definite integrals without using Riemann sums or calculating areas. The theorem is comprised of two parts, the first of which, the Fundamental Theorem of Calculus, Part 1, is stated here. Part 1 establishes the relationship between differentiation and integration.

Theorem: Fundamental Theorem of Calculus, Part 1

If $f(x)$ is continuous over an interval $[a,b],$ and the function $F(x)$ is defined by

$$
F(x)=\int _{a}^{x}f(t)dt, \tag{5.16}
$$

then $F'\text{(}x)=f(x)$ over $(a,b).$

Before we delve into the proof, a couple of subtleties are worth mentioning here. First, a comment on the notation. Note that we have defined a function, $F(x),$ as the definite integral of another function, $f(t),$ from the point a to the point x. At first glance, this is confusing, because we have said several times that a definite integral is a number, and here it looks like it’s a function. The key here is to notice that for any particular value of x, the definite integral is a number. So the function $F(x)$ returns a number (the value of the definite integral) for each value of x.

Second, it is worth commenting on some of the key implications of this theorem. There is a reason it is called the Fundamental Theorem of Calculus. Not only does it establish a relationship between integration and differentiation, but also it guarantees that any integrable function has an antiderivative.

Proof

Applying the definition of the derivative, we have

$$
\begin{aligned}F'\text{(}x) & =\lim_{h\to 0}\,\frac{F(x+h)-F(x)}{h} \\ & =\lim_{h\to 0}\,\frac{1}{h}[\int _{a}^{x+h}f(t)dt-\int _{a}^{x}f(t)dt] \\ & =\lim_{h\to 0}\,\frac{1}{h}[\int _{a}^{x+h}f(t)dt+\int _{x}^{a}f(t)dt] \\ & =\lim_{h\to 0}\,\frac{1}{h}\int _{x}^{x+h}f(t)dt.\end{aligned}
$$

Looking carefully at this last expression, we see $\frac{1}{h}\int _{x}^{x+h}f(t)dt$ is just the average value of the function $f(x)$ over the interval $[x,x+h].$ Therefore, by Section 5.3, there is some number c in $[x,x+h]$ such that

$$
\frac{1}{h}\int _{x}^{x+h}f(x)dx=f(c).
$$

In addition, since c is between x and x + h, c approaches x as h approaches zero. Also, since $f(x)$ is continuous, we have $\lim_{h\to 0}f(c)=\lim_{c\to x}f(c)=f(x).$ Putting all these pieces together, we have

$$
\begin{aligned}F'\text{(}x) & =\lim_{h\to 0}\,\frac{1}{h}\int _{x}^{x+h}f(x)dx \\ & =\lim_{h\to 0}f(c) \\ & =f(x),\end{aligned}
$$

and the proof is complete.

□

Confirm these. They mention the topic, and the statement may be incomplete.

Unsure `3ce7a12c771c014f`, 5.3 The Fundamental Theorem of Calculus: The Fundamental Theorem of Calculus. fundamental theorem of calculus, part 1: uses a definite integral to define an antiderivative of a function

## Q26. How do I integrate by replacing an inside function and its derivative with a new variable?

Section: 5.5 Substitution
Answer confidence: unsure
Why the primary chunk: Substitution steps: set u equal to an inside function whose derivative is also in the integrand.
Primary answer chunk: cc82b3ee184b99e0

Chunk `cc82b3ee184b99e0`, primary, 5.5 Substitution, example

$$
\frac{u^{4}}{4}+C=\frac{(x^{2}-3)^{4}}{4}+C.
$$

We can generalize the procedure in the following Problem-Solving Strategy.

Problem-solving strategy: Integration by Substitution

1. Look carefully at the integrand and select an expression $g(x)$ within the integrand to set equal to u. Let’s select $g(x)$ such that $g'\text{(}x)$ is also part of the integrand.
2. Substitute $u=g(x)$ and $du=g'\text{(}x)dx$ into the integral.
3. We should now be able to evaluate the integral with respect to u. If the integral can’t be evaluated we need to go back and select a different expression to use as u.
4. Evaluate the integral in terms of u.
5. Write the result in terms of x and the expression $g(x).$

Example 5.30

Using Substitution to Find an Antiderivative

Use substitution to find the antiderivative $\int 6x(3x^{2}+4)^{4}dx.$

Solution

The first step is to choose an expression for u. We choose $u=3x^{2}+4$ because then $du=6xdx,$ and we already have du in the integrand. Write the integral in terms of u:

$$
\int 6x(3x^{2}+4)^{4}dx=\int u^{4}du.
$$

Remember that du is the derivative of the expression chosen for u, regardless of what is inside the integrand. Now we can evaluate the integral with respect to u:

$$
\begin{aligned}\int u^{4}du & =\frac{u^{5}}{5}+C \\ & =\frac{(3x^{2}+4)^{5}}{5}+C.\end{aligned}
$$

Analysis
We can check our answer by taking the derivative of the result of integration. We should obtain the integrand. Picking a value for C of 1, we let $y=\frac{1}{5}(3x^{2}+4)^{5}+1.$ We have

$$
y=\frac{1}{5}(3x^{2}+4)^{5}+1,
$$

so

$$
\begin{aligned}y' & =(\frac{1}{5})5(3x^{2}+4)^{4}6x \\ & =6x(3x^{2}+4)^{4}.\end{aligned}
$$

This is exactly the expression we started with inside the integrand.

Chunk `76cc78f33497020e`, also answers, 5.5 Substitution, definition

Substitution. integration by substitution: a technique for integration that allows integration of functions that are the result of a chain-rule derivative

## Q27. How do I find the area of a region trapped between two graphs?

Section: 6.1 Areas between Curves
Answer confidence: confident
Why the primary chunk: States the area between two curves as an integral of f-g. The Key Equations table writes the same integral.
Primary answer chunk: e6e588996e30037d

Chunk `e6e588996e30037d`, primary, 6.1 Areas between Curves, example

Theorem: Finding the Area between Two Curves

Let $f(x)$ and $g(x)$ be continuous functions such that $f(x)\ge g(x)$ over an interval $[a,b].$ Let $R$ denote the region bounded above by the graph of $f(x),$ below by the graph of $g(x),$ and on the left and right by the lines $x=a$ and $x=b,$ respectively. Then, the area of $R$ is given by

$$
A=\int _{a}^{b}[f(x)-g(x)]dx. \tag{6.1}
$$

We apply this theorem in the following example.

Example 6.1

Finding the Area of a Region between Two Curves 1

If R is the region bounded above by the graph of the function $f(x)=x+4$ and below by the graph of the function $g(x)=3-\frac{x}{2}$ over the interval $[1,4],$ find the area of region $R.$

Solution

The region is depicted in the following figure.

A region between two curves is shown where one curve is always greater than the other.

We have

$$
\begin{aligned}A & =\int _{a}^{b}[f(x)-g(x)]dx \\ & =\int _{1}^{4}[(x+4)-(3-\frac{x}{2})]dx=\int _{1}^{4}[\frac{3x}{2}+1]dx \\ & ={[\frac{3x^{2}}{4}+x]\,|}_{1}^{4}=(16-\frac{7}{4})=\frac{57}{4}.\end{aligned}
$$

The area of the region is $\frac{57}{4}\,{\text{units}}^{2}.$

Chunk `65692f46c5af272a`, also answers, 6.1 Areas between Curves, prose

Key Concepts

- Just as definite integrals can be used to find the area under a curve, they can also be used to find the area between two curves.
- To find the area between two curves defined by functions, integrate the difference of the functions.
- If the graphs of the functions cross, or if the region is complex, use the absolute value of the difference of the functions. In this case, it may be necessary to evaluate two or more integrals and add the results to find the area of the region.
- Sometimes it can be easier to integrate with respect to y to find the area. The principles are the same regardless of which variable is used as the variable of integration.

Key Equations

Table 6.1

Area between two curves, integrating on the x-axis | $A=\int _{a}^{b}[f(x)-g(x)]dx$
Area between two curves, integrating on the y-axis | $A=\int _{c}^{d}[u(y)-v(y)]dy$

## Q28. How do I compute the volume of a solid by stacking cross-sectional slices?

Section: 6.2 Determining Volumes by Slicing
Answer confidence: unsure
Why the primary chunk: Sets up cross-sectional area A(x). Confirm the volume integral is in this chunk.
Primary answer chunk: cc22596c0908d2ce

Chunk `cc22596c0908d2ce`, primary, 6.2 Determining Volumes by Slicing, prose

Volume and the Slicing Method

Just as area is the numerical measure of a two-dimensional region, volume is the numerical measure of a three-dimensional solid. Most of us have computed volumes of solids by using basic geometric formulas. The volume of a rectangular solid, for example, can be computed by multiplying length, width, and height: $V=lwh.$ The formulas for the volume of a sphere $(V=\frac{4}{3}\pi r^{3}),$ a cone $(V=\frac{1}{3}\pi r^{2}h),$ and a pyramid $(V=\frac{1}{3}Ah)$ have also been introduced. Although some of these formulas were derived using geometry alone, all these formulas can be obtained by using integration.

We can also calculate the volume of a cylinder. Although most of us think of a cylinder as having a circular base, such as a soup can or a metal rod, in mathematics the word cylinder has a more general meaning. To discuss cylinders in this more general context, we first need to define some vocabulary.

We define the cross-section of a solid to be the intersection of a plane with the solid. A cylinder is defined as any solid that can be generated by translating a plane region along a line perpendicular to the region, called the axis of the cylinder. Thus, all cross-sections perpendicular to the axis of a cylinder are identical. The solid shown in Figure 6.11 is an example of a cylinder with a noncircular base. To calculate the volume of a cylinder, then, we simply multiply the area of the cross-section by the height of the cylinder: $V=A\cdot h.$ In the case of a right circular cylinder (soup can), this becomes $V=\pi r^{2}h.$

Figure 6.11. Each cross-section of a particular cylinder is identical to the others.

If a solid does not have a constant cross-section (and it is not one of the other basic solids), we may not have a formula for its volume. In this case, we can use a definite integral to calculate the volume of the solid. We do this by slicing the solid into pieces, estimating the volume of each slice, and then adding those estimated volumes together. The slices should all be parallel to one another, and when we put all the slices together, we should get the whole solid. Consider, for example, the solid S shown in Figure 6.12, extending along the $x\text{-axis}.$

Figure 6.12. A solid with a varying cross-section.

We want to divide $S$ into slices perpendicular to the $x\text{-axis}.$ As we see later in the chapter, there may be times when we want to slice the solid in some other direction—say, with slices perpendicular to the y-axis. The decision of which way to slice the solid is very important. If we make the wrong choice, the computations can get quite messy. Later in the chapter, we examine some of these situations in detail and look at how to decide which way to slice the solid. For the purposes of this section, however, we use slices perpendicular to the $x\text{-axis}.$

Because the cross-sectional area is not constant, we let $A(x)$ represent the area of the cross-section at point $x.$ Now let $P=\{x_{0},x_{1}\ldots,X_{n}\}$ be a regular partition of $[a,b],$ and for $i=1,2\ldots n,$ let $S_{i}$ represent the slice of $S$ stretching from $x_{i-1}\text{to}\,x_{i}.$ The following figure shows the sliced solid with $n=3.$

Figure 6.13. The solid $S$ has been divided into three slices perpendicular to the $x\text{-axis}.$

Chunk `23a6be79bc7849bf`, also answers, 6.2 Determining Volumes by Slicing, prose

Key Concepts

- Definite integrals can be used to find the volumes of solids. Using the slicing method, we can find a volume by integrating the cross-sectional area.
- For solids of revolution, the volume slices are often disks and the cross-sections are circles. The method of disks involves applying the method of slicing in the particular case in which the cross-sections are circles, and using the formula for the area of a circle.
- If a solid of revolution has a cavity in the center, the volume slices are washers. With the method of washers, the area of the inner circle is subtracted from the area of the outer circle before integrating.

Key Equations

Table 6.2

Disk Method along the x-axis | $V=\int _{a}^{b}\pi [f(x)]^{2}dx$
Disk Method along the y-axis | $V=\int _{c}^{d}\pi [g(y)]^{2}dy$
Washer Method | $V=\int _{a}^{b}\pi [(f(x))^{2}-(g(x))^{2}]dx$

## Q29. What is the arc length formula for a curve y = f(x)?

Section: 6.4 Arc Length of a Curve and Surface Area
Answer confidence: confident
Why the primary chunk: Writes the arc-length integral of sqrt(1+(f')^2). The Key Equations table repeats it.
Primary answer chunk: 49def047fbcfafb7

Chunk `49def047fbcfafb7`, primary, 6.4 Arc Length of a Curve and Surface Area, theorem

By the Pythagorean theorem, the length of the line segment is $\sqrt{(\Delta x)^{2}+(\Delta y_{i})^{2}}.$ We can also write this as $\Delta x\sqrt{1+((\Delta y_{i})\text{/}(\Delta x))^{2}}.$ Now, by the Mean Value Theorem, there is a point $x_{i}^{*}\in [x_{i-1},x_{i}]$ such that $f'(x_{i}^{*})=(\Delta y_{i})\text{/}(\Delta x).$ Then the length of the line segment is given by $\Delta x\sqrt{1+[f'(x_{i}^{*})]^{2}}.$ Adding up the lengths of all the line segments, we get

$$
\text{Arc Length}\,\approx \sum_{i=1}^{n}\sqrt{1+[f'(x_{i}^{*})]^{2}}\,\Delta x.
$$

This is a Riemann sum. Taking the limit as $n\to \infty,$ we have

$$
\text{Arc Length}=\lim_{n\to \infty }\sum_{i=1}^{n}\sqrt{1+[f'(x_{i}^{*})]^{2}}\,\Delta x=\int _{a}^{b}\sqrt{1+[f'(x)]^{2}}\,dx.
$$

We summarize these findings in the following theorem.

Theorem: Arc Length for y = f(x)

Let $f(x)$ be a smooth function over the interval $[a,b].$ Then the arc length of the portion of the graph of $f(x)$ from the point $(a,f(a))$ to the point $(b,\,f(b))$ is given by

$$
\text{Arc Length}=\int _{a}^{b}\sqrt{1+[f'(x)]^{2}}\,dx. \tag{6.7}
$$

Note that we are integrating an expression involving $f'(x),$ so we need to be sure $f'(x)$ is integrable. This is why we require $f(x)$ to be smooth. The following example shows how to apply the theorem.

Chunk `22604e137d0ae11c`, also answers, 6.4 Arc Length of a Curve and Surface Area, prose

Key Concepts

- The arc length of a curve can be calculated using a definite integral.
- The arc length is first approximated using line segments, which generates a Riemann sum. Taking a limit then gives us the definite integral formula. The same process can be applied to functions of $y.$
- The concepts used to calculate the arc length can be generalized to find the surface area of a surface of revolution.
- The integrals generated by both the arc length and surface area formulas are often difficult to evaluate. It may be necessary to use a computer or calculator to approximate the values of the integrals.

Key Equations

Table 6.4

Arc Length of a Function of x | $\text{Arc Length}=\int _{a}^{b}\sqrt{1+[f'(x)]^{2}}\,dx$
Arc Length of a Function of y | $\text{Arc Length}=\int _{c}^{d}\sqrt{1+[g'(y)]^{2}}\,dy$
Surface Area of a Function of x | $\text{Surface Area}=\int _{a}^{b}(2\pi f(x)\sqrt{1+(f'(x))^{2}})dx$

## Q30. What differential equation describes exponential growth and decay?

Section: 6.8 Exponential Growth and Decay
Answer confidence: confident
Why the primary chunk: Derives y'=ky for exponential growth. The Key Concepts chunk states the same equation.
Primary answer chunk: b057326f3e1de144

Chunk `b057326f3e1de144`, primary, 6.8 Exponential Growth and Decay, example

Learning objectives

- Use the exponential growth model in applications, including population growth and compound interest.
- Explain the concept of doubling time.
- Use the exponential decay model in applications, including radioactive decay and Newton’s law of cooling.
- Explain the concept of half-life.

One of the most prevalent applications of exponential functions involves growth and decay models. Exponential growth and decay show up in a host of natural applications. From population growth and continuously compounded interest to radioactive decay and Newton’s law of cooling, exponential functions are ubiquitous in nature. In this section, we examine exponential growth and decay in the context of some of these applications.

Exponential Growth Model

Many systems exhibit exponential growth. These systems follow a model of the form $y=y_{0}e^{kt},$ where $y_{0}$ represents the initial state of the system and $k$ is a positive constant, called the growth constant. Notice that in an exponential growth model, we have

$$
y'=ky_{0}e^{kt}=ky. \tag{6.27}
$$

That is, the rate of growth is proportional to the current function value. This is a key feature of exponential growth. Equation 6.27 involves derivatives and is called a differential equation. We learn more about differential equations in Introduction to Differential Equations.

Rule: Exponential Growth Model

Systems that exhibit exponential growth increase according to the mathematical model

$$
y=y_{0}e^{kt},
$$

where $y_{0}$ represents the initial state of the system and $k>0$ is a constant, called the growth constant.

Population growth is a common example of exponential growth. Consider a population of bacteria, for instance. It seems plausible that the rate of population growth would be proportional to the size of the population. After all, the more bacteria there are to reproduce, the faster the population grows. Figure 6.79 and Table 6.8 represent the growth of a population of bacteria with an initial population of $200$ bacteria and a growth constant of $0.02.$ Notice that after only $2$ hours $(120$ minutes), the population is $10$ times its original size!

Figure 6.79. An example of exponential growth for bacteria.

Table 6.8. Exponential Growth of a Bacterial Population

Time (min) | Population Size (no. of bacteria)
$10$ | $244$
$20$ | $298$
$30$ | $364$
$40$ | $445$
$50$ | $544$
$60$ | $664$
$70$ | $811$
$80$ | $991$
$90$ | $1210$
$100$ | $1478$
$110$ | $1805$
$120$ | $2205$

Note that we are using a continuous function to model what is inherently discrete behavior. At any given time, the real-world population contains a whole number of bacteria, although the model takes on noninteger values. When using exponential growth models, we must always be careful to interpret the function values in the context of the phenomenon we are modeling.

Example 6.42

Population Growth

Consider the population of bacteria described earlier. This population grows according to the function $f(t)=200e^{0.02t},$ where t is measured in minutes. How many bacteria are present in the population after $5$ hours $(300$ minutes)? When does the population reach $100,000$ bacteria?

Solution

We have $f(t)=200e^{0.02t}.$ Then

$$
f(300)=200e^{0.02(300)}\approx 80,686.
$$

There are $80,686$ bacteria in the population after $5$ hours.
To find when the population reaches $100,000$ bacteria, we solve the equation

$$
\begin{aligned}100,000 & = & 200e^{0.02t} \\ 500 & = & e^{0.02t} \\ \ln \,500 & = & 0.02t \\ t & = & \frac{\ln \,500}{0.02}\approx 310.73.\end{aligned}
$$

The population reaches $100,000$ bacteria after $310.73$ minutes.

Chunk `0e98c57d627ecea7`, also answers, 6.8 Exponential Growth and Decay, prose

Key Concepts

- Exponential growth and exponential decay are two of the most common applications of exponential functions.
- Systems that exhibit exponential growth follow a model of the form $y=y_{0}e^{kt}.$
- In exponential growth, the rate of growth is proportional to the quantity present. In other words, $y'=ky.$
- Systems that exhibit exponential growth have a constant doubling time, which is given by $(\ln \,2)\text{/}k.$
- Systems that exhibit exponential decay follow a model of the form $y=y_{0}e^{-kt}.$
- Systems that exhibit exponential decay have a constant half-life, which is given by $(\ln \,2)\text{/}k.$

## Q31. What is the formula for linear thermal expansion?

Section: 1.3 Thermal Expansion
Answer confidence: confident
Why the primary chunk: States Delta L = alpha L Delta T.
Primary answer chunk: 037739d45f25edba

Chunk `037739d45f25edba`, primary, 1.3 Thermal Expansion, prose

Learning objectives

By the end of this section, you will be able to:

- Answer qualitative questions about the effects of thermal expansion
- Solve problems involving thermal expansion, including those involving thermal stress

The expansion of alcohol in a thermometer is one of many commonly encountered examples of thermal expansion, which is the change in size or volume of a given system as its temperature changes. The most visible example is the expansion of hot air. When air is heated, it expands and becomes less dense than the surrounding air, which then exerts an (upward) force on the hot air and makes steam and smoke rise, hot air balloons float, and so forth. The same behavior happens in all liquids and gases, driving natural heat transfer upward in homes, oceans, and weather systems, as we will discuss in an upcoming section. Solids also undergo thermal expansion. Railroad tracks and bridges, for example, have expansion joints to allow them to freely expand and contract with temperature changes, as shown in Figure 1.5.

Figure 1.5. (a) Thermal expansion joints like these in the (b) Trojan Bridge in Prague, Czech Republic allow bridges to change length without buckling. (credit: modification of works by “ŠJů”/Wikimedia Commons)

What is the underlying cause of thermal expansion? As previously mentioned, an increase in temperature means an increase in the kinetic energy of individual atoms. In a solid, unlike in a gas, the molecules are held in place by forces from neighboring molecules; as we saw in Oscillations, the forces can be modeled as in harmonic springs described by the Lennard-Jones potential. Energy in Simple Harmonic Motion shows that such potentials are asymmetrical in that the potential energy increases more steeply when the molecules get closer to each other than when they get farther away. Thus, at a given kinetic energy, the distance moved is greater when neighbors move away from each other than when they move toward each other. The result is that increased kinetic energy (increased temperature) increases the average distance between molecules—the substance expands.

For most substances under ordinary conditions, it is an excellent approximation that there is no preferred direction (that is, the solid is “isotropic”), and an increase in temperature increases the solid’s size by a certain fraction in each dimension. Therefore, if the solid is free to expand or contract, its proportions stay the same; only its overall size changes.

According to experiments, the dependence of thermal expansion on temperature, substance, and original initial length is summarized in the equation

$$
\frac{dL}{dT}=\alpha L \tag{1.1}
$$

where $\frac{dL}{dT}$ is the instantaneous change in length per temperature, L is the length, and $\alpha$ is the coefficient of linear expansion, a material property that varies slightly with temperature. As $\alpha$ is nearly constant and also very small, for practical purposes, we use the linear approximation:

$$
\Delta L=\alpha L\Delta T \tag{1.2}
$$

where $\Delta L$ is the change in length and $\Delta T$ is the change in temperature.

Confirm these. They mention the topic, and the statement may be incomplete.

Unsure `de322d2c67083c91`, 1.3 Thermal Expansion: Thermal Expansion. coefficient of linear expansion: ( $\alpha$ ) material property that gives the change in length, per unit length, per $1-^{\circ}\text{C}$ change in temperature; a constant used in the calculation of linear expansion; the coefficient of linear expansion depends to some degree on the temperature of the material

## Q32. What is specific heat?

Section: 1.4 Heat Transfer, Specific Heat, and Calorimetry
Answer confidence: confident
Why the primary chunk: Defines specific heat c. The opener only defines heat and the calorie.
Primary answer chunk: 4f30afe9b20ece5f

Chunk `4f30afe9b20ece5f`, primary, 1.4 Heat Transfer, Specific Heat, and Calorimetry, prose

A practical approximation for the relationship between heat transfer and temperature change is:

$$
Q=mc\Delta T, \tag{1.5}
$$

where Q is the symbol for heat transfer (“quantity of heat”), m is the mass of the substance, and $\Delta T$ is the change in temperature. The symbol c stands for the specific heat (also called “specific heat capacity”) and depends on the material and phase. In the SI system, the specific heat is numerically equal to the amount of heat necessary to change the temperature of $1.00$ kg of mass by $1.00\,^{\circ}\text{C}$. The SI unit for specific heat is $\text{J/}(\text{kg}\,\times \,\text{K})$ or $\text{J/}(\text{kg}\,\times \,\text{°C})$. (Recall that the temperature change $\Delta T$ is the same in units of kelvin and degrees Celsius.)

Values of specific heat must generally be measured, because there is no simple way to calculate them precisely. Table 1.5 lists representative values of specific heat for various substances. We see from this table that the specific heat of water is five times that of glass and 10 times that of iron, which means that it takes five times as much heat to raise the temperature of water a given amount as for glass, and 10 times as much as for iron. In fact, water has one of the largest specific heats of any material, which is important for sustaining life on Earth.

The specific heats of gases depend on what is maintained constant during the heating—typically either the volume or the pressure. In the table, the first specific heat value for each gas is measured at constant volume, and the second (in parentheses) is measured at constant pressure. We will return to this topic in the chapter on the kinetic theory of gases.

Table 1.5. Specific Heats of Various Substances[1]

Substances | Specific Heat (c)
Solids | $\text{J/(kg}\cdot ^{\circ}\text{C)}$ | $\text{kcal/(kg}\cdot ^{\circ}{\text{C)}}^{[2]}$
Aluminum | 900 | 0.215
Asbestos | 800 | 0.19
Concrete, granite (average) | 840 | 0.20
Copper | 387 | 0.0924
Glass | 840 | 0.20
Gold | 129 | 0.0308
Human body (average at $37\,^{\circ}\text{C}$ ) | 3500 | 0.83
Ice (average, $-50\,\text{°C}\,\text{to}\,0\,^{\circ}\text{C}$ ) | 2090 | 0.50
Iron, steel | 452 | 0.108
Lead | 128 | 0.0305
Silver | 235 | 0.0562
Wood | 1700 | 0.40
Liquids
Benzene | 1740 | 0.415
Ethanol | 2450 | 0.586
Glycerin | 2410 | 0.576
Mercury | 139 | 0.0333
Water $(15.0\,^{\circ}\text{C})$ | 4186 | 1.000
Gases[3]
Air (dry) | 721 (1015) | 0.172 (0.242)
Ammonia | 1670 (2190) | 0.399 (0.523)
Carbon dioxide | 638 (833) | 0.152 (0.199)
Nitrogen | 739 (1040) | 0.177 (0.248)
Oxygen | 651 (913) | 0.156 (0.218)
Steam $(100\,^{\circ}\text{C})$ | 1520 (2020) | 0.363 (0.482)

In general, specific heat also depends on temperature. Thus, a precise definition of c for a substance must be given in terms of an infinitesimal change in temperature. To do this, we note that $c=\frac{1}{m}\,\frac{\Delta Q}{\Delta T}$ and replace $\Delta$ with d:

Chunk `b387af0edef643a6`, also answers, 1.4 Heat Transfer, Specific Heat, and Calorimetry, definition

Heat Transfer, Specific Heat, and Calorimetry. specific heat: amount of heat necessary to change the temperature of 1.00 kg of a substance by $1.00\,^{\circ}\text{C}$; also called “specific heat capacity”

## Q33. What is the difference between heat moving by conduction, convection, and radiation?

Section: 1.6 Mechanisms of Heat Transfer
Answer confidence: confident
Why the primary chunk: Defines conduction, convection, and radiation as the three mechanisms.
Primary answer chunk: 00b28f50194b6386

Chunk `00b28f50194b6386`, primary, 1.6 Mechanisms of Heat Transfer, prose

Learning objectives

By the end of this section, you will be able to:
- Explain some phenomena that involve conductive, convective, and radiative heat transfer
- Solve problems on the relationships between heat transfer, time, and rate of heat transfer
- Solve problems using the formulas for conduction and radiation

Just as interesting as the effects of heat transfer on a system are the methods by which it occurs. Whenever there is a temperature difference, heat transfer occurs. It may occur rapidly, as through a cooking pan, or slowly, as through the walls of a picnic ice chest. So many processes involve heat transfer that it is hard to imagine a situation where no heat transfer occurs. Yet every heat transfer takes place by only three methods:

1. Conduction is heat transfer through stationary matter by physical contact. (The matter is stationary on a macroscopic scale—we know that thermal motion of the atoms and molecules occurs at any temperature above absolute zero.) Heat transferred from the burner of a stove through the bottom of a pan to food in the pan is transferred by conduction.
2. Convection is the heat transfer by the macroscopic movement of a fluid. This type of transfer takes place in a forced-air furnace and in weather systems, for example.
3. Heat transfer by radiation occurs when microwaves, infrared radiation, visible light, or another form of electromagnetic radiation is emitted or absorbed. An obvious example is the warming of Earth by the Sun. A less obvious example is thermal radiation from the human body.

In the illustration at the beginning of this chapter, the fire warms the snowshoers’ faces largely by radiation. Convection carries some heat to them, but most of the air flow from the fire is upward (creating the familiar shape of flames), carrying heat to the food being cooked and into the sky. The snowshoers wear clothes designed with low conductivity to prevent heat flow out of their bodies.

In this section, we examine these methods in some detail. Each method has unique and interesting characteristics, but all three have two things in common: there is a net transfer of heat solely because of a temperature difference, and the greater the temperature difference, the faster the heat transfer (Figure 1.19).

Figure 1.19. In a fireplace, heat transfer occurs by all three methods: conduction, convection, and radiation. Radiation is responsible for most of the heat transferred into the room. Heat transfer also occurs through conduction into the room, but much slower. Heat transfer by convection also occurs through cold air entering the room around windows and hot air leaving the room by rising up the chimney. Convection also contributes to heat transfer indirectly by circulating the air in the room and thereby increasing conduction.

Chunk `97054fc5b4e4bda9`, also answers, 1.6 Mechanisms of Heat Transfer, prose

Summary

- Heat is transferred by three different methods: conduction, convection, and radiation.
- Heat conduction is the transfer of heat between two objects in direct contact with each other.
- The rate of heat transfer P (energy per unit time) is proportional to the temperature difference via conduction through a slab of material with ends in contact with two objects at different temperatures $T_{h}$ and $T_{c}$ is proportional to the temperature difference $T_{h}\,-\,T_{c}$ and the contact area A, and inversely proportional to the distance d between the ends.
- Convection is heat transfer by the macroscopic movement of mass. Convection can be natural or forced, and generally transfers thermal energy faster than conduction.
- Radiation is heat transfer through the emission or absorption of electromagnetic waves.
- The rate of radiative heat transfer is proportional to the emissivity e. For a perfect blackbody, $e=1$, whereas a perfectly white, clear, or reflective body has $e=0$, with real objects having values of e between 1 and 0.
- The rate of heat emission depends on the surface area and the fourth power of the absolute temperature:

$$ P=\sigma eAT^{4}, $$

where $\sigma =5.67\,\times \,{10}^{-8}\,\text{J/s}\cdot {\text{m}}^{2}\cdot {\text{K}}^{4}$ is the Stefan-Boltzmann constant and e is the emissivity of the body. The net rate of heat transfer from an object by radiation is

$$ \frac{Q_{\text{net}}}{t}=\sigma eA(T_{2}{}^{4}-T_{1}{}^{4}), $$

where $T_{1}$ is the temperature of the object surrounded by an environment with uniform temperature $T_{2}$ and e is the emissivity of the object.

Key Equations

Table 1.6

Linear thermal expansion | $\Delta L=\alpha L\Delta T$
Thermal expansion in two dimensions | $\Delta A=2\alpha A\Delta T$
Thermal expansion in three dimensions | $\Delta V=\beta V\Delta T$
Heat transfer | $Q=mc\Delta T$
Transfer of heat in a calorimeter | $Q_{\text{cold}}+Q_{\text{hot}}=0$
Heat due to phase change (melting and freezing) | $Q=mL_{\text{f}}$
Heat due to phase change (evaporation and condensation) | $Q=mL_{\text{v}}$
Rate of conductive heat transfer | $P=\frac{kA(T_{h}-T_{c})}{d}$
Net rate of heat transfer by radiation | $P_{\text{net}}=\sigma eA(T_{2}{}^{4}-T_{1}{}^{4})$

Conceptual Questions

## Q34. State the ideal gas law used in the molecular model of an ideal gas.

Section: 2.1 Molecular Model of an Ideal Gas
Answer confidence: confident
Why the primary chunk: States the ideal-gas law pV=NkT used in the molecular model.
Primary answer chunk: 59de394337286ad9

Chunk `59de394337286ad9`, primary, 2.1 Molecular Model of an Ideal Gas, prose

The ideal gas law states that

$$
pV=Nk_{\text{B}}T, \tag{2.1}
$$

where p is the absolute pressure of a gas, V is the volume it occupies, N is the number of molecules in the gas, and T is its absolute temperature.

The constant $k_{\text{B}}$ is called the Boltzmann constant in honor of the Austrian physicist Ludwig Boltzmann (1844–1906) and has the value

$$
k_{\text{B}}=1.38\,\times \,{10}^{-23}\,\text{J/K}.
$$

The ideal gas law describes the behavior of any real gas when its density is low enough or its temperature high enough that it is far from liquefaction. This encompasses many practical situations. In the next section, we’ll see why it’s independent of the type of gas.

In many situations, the ideal gas law is applied to a sample of gas with a constant number of molecules; for instance, the gas may be in a sealed container. If N is constant, then solving for N shows that pV /T is constant. We can write that fact in a convenient form:

$$
\frac{p_{1}V_{1}}{T_{1}}=\frac{p_{2}V_{2}}{T_{2}}, \tag{2.2}
$$

where the subscripts 1 and 2 refer to any two states of the gas at different times. Again, the temperature must be expressed in kelvin and the pressure must be absolute pressure, which is the sum of gauge pressure and atmospheric pressure.

## Q35. Why does the pressure of a gas in a rigid container rise when its molecules move faster?

Section: 2.2 Pressure, Temperature, and RMS Speed
Answer confidence: unsure
Why the primary chunk: Puts molecular speed into the force on the wall. Confirm it says faster molecules raise the pressure.
Primary answer chunk: c3fa14dd00e66739

Chunk `c3fa14dd00e66739`, primary, 2.2 Pressure, Temperature, and RMS Speed, prose

$$
F=N\frac{m}{l}(\frac{1}{N}\sum_{i=1}^{N}v_{ix}^{2})=N\frac{m\overline{v_{x}^{2}}}{l}.
$$

We want the force in terms of the speed v, rather than the x-component of the velocity. Note that the total velocity squared is the sum of the squares of its components, so that

$$
\overline{v^{2}}=\overline{v_{x}^{2}}+\overline{v_{y}^{2}}+\overline{v_{z}^{2}}.
$$

With the assumption of isotropy, the three averages on the right side are equal, so

$$
\overline{v^{2}}=3\overline{v_{ix}^{2}}.
$$

Substituting this into the expression for F gives

$$
F=N\frac{m\overline{v^{2}}}{3l}.
$$

The pressure is F/A, so we obtain

$$
p=\frac{F}{A}=N\frac{m\overline{v^{2}}}{3Al}=\frac{Nm\overline{v^{2}}}{3V},
$$

where we used $V=Al$ for the volume. This gives the important result

$$
pV=\frac{1}{3}\,Nm\overline{v^{2}}. \tag{2.5}
$$

Combining this equation with $pV=Nk_{\text{B}}T$ gives

$$
\frac{1}{3}\,Nm\overline{v^{2}}=Nk_{\text{B}}T.
$$

We can get the average kinetic energy of a molecule, $\frac{1}{2}\,m\overline{v^{2}}$, from the left-hand side of the equation by dividing out N and multiplying by 3/2.

The average kinetic energy of a molecule is directly proportional to its absolute temperature:

$$
\overline{K}=\frac{1}{2}\,m\overline{v^{2}}=\frac{3}{2}\,k_{\text{B}}T. \tag{2.6}
$$

The equation $\overline{K}=\frac{3}{2}\,k_{\text{B}}T$ is the average kinetic energy per molecule. Note in particular that nothing in this equation depends on the molecular mass (or any other property) of the gas, the pressure, or anything but the temperature. If samples of helium and xenon gas, with very different molecular masses, are at the same temperature, the molecules have the same average kinetic energy.

The internal energy of a thermodynamic system is the sum of the mechanical energies of all of the molecules in it. We can now give an equation for the internal energy of a monatomic ideal gas. In such a gas, the molecules’ only energy is their translational kinetic energy. Therefore, denoting the internal energy by $E_{\text{int}},$ we simply have $E_{\text{int}}=N\overline{K},$ or

$$
E_{\text{int}}=\frac{3}{2}\,Nk_{\text{B}}T. \tag{2.7}
$$

Often we would like to use this equation in terms of moles:

## Q36. State the first law of thermodynamics.

Section: 3.3 First Law of Thermodynamics
Also acceptable: 3.4 Thermodynamic Processes; 4.2 Heat Engines
Answer confidence: confident
Why the primary chunk: States the first law Delta E_int = Q - W.
Primary answer chunk: 29afbde41a61ac67

Chunk `29afbde41a61ac67`, primary, 3.3 First Law of Thermodynamics, prose

Learning objectives

By the end of this section, you will be able to:
- State the first law of thermodynamics and explain how it is applied
- Explain how heat transfer, work done, and internal energy change are related in any thermodynamic process

Now that we have seen how to calculate internal energy, heat, and work done for a thermodynamic system undergoing change during some process, we can see how these quantities interact to affect the amount of change that can occur. This interaction is given by the first law of thermodynamics. British scientist and novelist C. P. Snow (1905–1980) is credited with a joke about the four laws of thermodynamics. His humorous statement of the first law of thermodynamics is stated “you can’t win,” or in other words, you cannot get more energy out of a system than you put into it. We will see in this chapter how internal energy, heat, and work all play a role in the first law of thermodynamics.

Suppose Q represents the heat exchanged between a system and the environment, and W is the work done by or on the system. The first law states that the change in internal energy of that system is given by $Q-W$. Since added heat increases the internal energy of a system, Q is positive when it is added to the system and negative when it is removed from the system.

When a gas expands, it does work and its internal energy decreases. Thus, W is positive when work is done by the system and negative when work is done on the system. This sign convention is summarized in Table 3.1. The first law of thermodynamics is stated as follows:

Associated with every equilibrium state of a system is its internal energy $E_{\text{int}}.$ The change in $E_{\text{int}}$ for any transition between two equilibrium states is

$$
\Delta E_{\text{int}}=Q-W \tag{3.7}
$$

where Q and W represent, respectively, the heat exchanged by the system and the work done by or on the system.

Table 3.1

Thermodynamic Sign Conventions for Heat and Work
Process | Convention
Heat added to system | $Q>0$
Heat removed from system | $Q<0$
Work done by system | $W>0$
Work done on system | $W<0$

The first law is a statement of energy conservation. It tells us that a system can exchange energy with its surroundings by the transmission of heat and by the performance of work. The net energy exchanged is then equal to the change in the total mechanical energy of the molecules of the system (i.e., the system’s internal energy). Thus, if a system is isolated, its internal energy must remain constant.

Although Q and W both depend on the thermodynamic path taken between two equilibrium states, their difference $Q-W$ does not. Figure 3.7 shows the pV diagram of a system that is making the transition from A to B repeatedly along different thermodynamic paths. Along path 1, the system absorbs heat $Q_{1}$ and does work $W_{1};$ along path 2, it absorbs heat $Q_{2}$ and does work $W_{2},$ and so on. The values of $Q_{i}$ and $W_{i}$ may vary from path to path, but we have

$$
Q_{1}-W_{1}=Q_{2}-W_{2}=\cdots =Q_{i}-W_{i}=\cdots,
$$

or

Chunk `86382a96e702029f`, also answers, 3.3 First Law of Thermodynamics, definition

First Law of Thermodynamics. first law of thermodynamics: the change in internal energy for any transition between two equilibrium states is $\Delta E_{\text{int}}=Q-W$

## Q37. What do the Kelvin and Clausius statements of the second law of thermodynamics say?

Section: 4.4 Statements of the Second Law of Thermodynamics
Answer confidence: confident
Why the primary chunk: The primary chunk states both formulations. Each glossary chunk states one of them.
Primary answer chunk: 5599f1aed1264a22

Chunk `5599f1aed1264a22`, primary, 4.4 Statements of the Second Law of Thermodynamics, prose

Summary

- The Kelvin statement of the second law of thermodynamics: It is impossible to convert the heat from a single source into work without any other effect.
- The Kelvin statement and Clausius statement of the second law of thermodynamics are equivalent.

Chunk `e87f0d3d55cb5def`, also answers, 4.4 Statements of the Second Law of Thermodynamics, definition

Statements of the Second Law of Thermodynamics. Kelvin statement of the second law of thermodynamics: it is impossible to convert the heat from a single source into work without any other effect

Chunk `3ebacd6701b860a1`, also answers, 4.1 Reversible and Irreversible Processes, definition

Reversible and Irreversible Processes. Clausius statement of the second law of thermodynamics: heat never flows spontaneously from a colder object to a hotter object

## Q38. What is the highest efficiency a heat engine can reach when it operates between two fixed temperatures?

Section: 4.5 The Carnot Cycle
Answer confidence: confident
Why the primary chunk: States Carnot efficiency e=1-Tc/Th.
Primary answer chunk: 9e0bc8db6e6b5c22

Chunk `9e0bc8db6e6b5c22`, primary, 4.5 The Carnot Cycle, prose

$$ Q_{\text{c}}=nRT_{\text{c}}\,\ln \frac{V_{O}}{V_{P}}, $$

where $Q_{\text{c}}$ is the heat dumped to the cold reservoir by the gas.
4. Adiabatic compression. The gas is thermally isolated and returned to its initial state by compression. In this process, work $W_{4}$ is done on the gas. Because the compression is adiabatic, the temperature of the gas rises—from $T_{\text{c}}\,\text{to}\,T_{\text{h}}$ in this particular case. The reasoning of step 2 now gives

$$ T_{\text{c}}V_{P}{}^{\gamma -1}=T_{\text{h}}V_{M}{}^{\gamma -1}. $$

The total work done by the gas in the Carnot cycle is given by

$$ W=W_{1}+W_{2}-W_{3}-W_{4}. $$

This work is equal to the area enclosed by the loop shown in the pV diagram of Figure 4.12. Because the initial and final states of the system are the same, the change of the internal energy of the gas in the cycle must be zero, that is, $\Delta E_{\text{int}}=0$. The first law of thermodynamics then gives

$$
W=Q-\Delta E_{\text{int}}=(Q_{\text{h}}-Q_{\text{c}})-0,
$$

and

$$
W=Q_{\text{h}}-Q_{\text{c}}.
$$

To find the efficiency of this engine, we first divide $Q_{\text{c}}\,\text{by}\,Q_{\text{h}}:$

$$
\frac{Q_{\text{c}}}{Q_{\text{h}}}=\frac{T_{\text{c}}}{T_{\text{h}}}\,\frac{\ln V_{O}\text{/}V_{P}}{\ln V_{N}\text{/}V_{M}}.
$$

When the adiabatic constant from step 2 is divided by that of step 4, we find

$$
\frac{V_{O}}{V_{P}}=\frac{V_{N}}{V_{M}}.
$$

Substituting this into the equation for $Q_{\text{c}}\text{/}Q_{\text{h}},$ we obtain

$$
\frac{Q_{\text{c}}}{Q_{\text{h}}}=\frac{T_{\text{c}}}{T_{\text{h}}}.
$$

Finally, with Equation 4.2, we find that the efficiency of this ideal gas Carnot engine is given by

$$
e=1-\frac{T_{\text{c}}}{T_{\text{h}}}. \tag{4.5}
$$

An engine does not necessarily have to follow a Carnot engine cycle. All engines, however, have the same net effect, namely the absorption of heat from a hot reservoir, the production of work, and the discarding of heat to a cold reservoir. This leads us to ask: Do all reversible cycles operating between the same two reservoirs have the same efficiency? The answer to this question comes from the second law of thermodynamics discussed earlier: All reversible engine cycles produce exactly the same efficiency. Also, as you might expect, all real engines operating between two reservoirs are less efficient than reversible engines operating between the same two reservoirs. This too is a consequence of the second law of thermodynamics shown earlier.

## Q39. What quantity measures how many ways the microscopic arrangement of a thermodynamic system can be realized?

Section: 4.7 Entropy on a Microscopic Scale
Answer confidence: unsure
Why the primary chunk: Introduces entropy on a microscopic scale. Confirm it identifies entropy as the count of arrangements, rather than only the objectives.
Primary answer chunk: 657a917bad2c04e6

Chunk `657a917bad2c04e6`, primary, 4.7 Entropy on a Microscopic Scale, prose

Learning objectives

By the end of this section, you will be able to:

- Interpret the meaning of entropy at a microscopic scale
- Calculate a change in entropy for an irreversible process of a system and contrast with the change in entropy of the universe
- Explain the third law of thermodynamics

We have seen how entropy is related to heat exchange at a particular temperature. In this section, we consider entropy from a statistical viewpoint. Although the details of the argument are beyond the scope of this textbook, it turns out that entropy can be related to how disordered or randomized a system is—the more it is disordered, the higher is its entropy. For example, a new deck of cards is very ordered, as the cards are arranged numerically by suit. In shuffling this new deck, we randomize the arrangement of the cards and therefore increase its entropy (Figure 4.17). Thus, by picking one card off the top of the deck, there would be no indication of what the next selected card will be.

Figure 4.17. The entropy of a new deck of cards goes up after the dealer shuffles them. (credit: “Rommel SK”/YouTube)

The second law of thermodynamics requires that the entropy of the universe increase in any irreversible process. Thus, in terms of order, the second law may be stated as follows:

In any irreversible process, the universe becomes more disordered. For example, the irreversible free expansion of an ideal gas, shown in Figure 4.2, results in a larger volume for the gas molecules to occupy. A larger volume means more possible arrangements for the same number of atoms, so disorder is also increased. As a result, the entropy of the gas has gone up. The gas in this case is a closed system, and the process is irreversible. Changes in phase also illustrate the connection between entropy and disorder.

## Q40. State Coulomb's law for the force between two point charges.

Section: 5.3 Coulomb's Law
Answer confidence: unsure
Why the primary chunk: States that the force between point charges is proportional to both charges. Confirm the inverse-square formula is in this chunk.
Primary answer chunk: 3e331c2bc59ceebe

Chunk `3e331c2bc59ceebe`, primary, 5.3 Coulomb's Law, prose

Learning objectives

By the end of this section, you will be able to:

- Describe the electric force, both qualitatively and quantitatively
- Calculate the force that charges exert on each other
- Determine the direction of the electric force for different source charges
- Correctly describe and apply the superposition principle for multiple source charges

Experiments with electric charges have shown that if two objects each have electric charge, then they exert an electric force on each other. The magnitude of the force is linearly proportional to the net charge on each object and inversely proportional to the square of the distance between them. (Interestingly, the force does not depend on the mass of the objects.) The direction of the force vector is along the imaginary line joining the two objects and is dictated by the signs of the charges involved.

Let

- ${\vec{\text{F}}}_{12}=$ the vector force exerted by charge 1 on charge 2;
- ${\vec{\text{r}}}_{12}=$ the vector displacement from $q_{1}$ to $q_{2}$.

The magnitude of the electric force $\text{F}$ on one of the charges is proportional to the magnitude of its own charge and the magnitude of the other charge, and is inversely proportional to the square of the distance between them:

$$
F\propto \frac{q_{1}q_{2}}{r_{12}^{2}}.
$$

This proportionality becomes an equality with the introduction of a proportionality constant. For reasons that will become clear in a later chapter, the proportionality constant that we use is actually a collection of constants. (We discuss this constant shortly.)

The magnitude of the electric force (or Coulomb force) between two electrically charged particles is equal to

$$
|{\vec{\text{F}}}_{12}|=\frac{1}{4\pi \epsilon _{0}}\,\frac{|q_{1}q_{2}|}{r_{12}^{2}} \tag{5.1}
$$

If the charges have the same sign, the force is in the same direction as $\vec{r}$ showing a repelling force. If the charges have different signs, the force is in the opposite direction of $\vec{\text{r}}$ showing an attracting force. (Figure 5.14).

Figure 5.14. The electrostatic force $\vec{\text{F}}$ between point charges $q_{1}$ and $q_{2}$ separated by a distance r is given by Coulomb’s law. Note that Newton’s third law (every force exerted creates an equal and opposite force) applies as usual—the force on $q_{1}$ is equal in magnitude and opposite in direction to the force it exerts on $q_{2}$. (a) Like charges; (b) unlike charges.

It is important to note that the electric force is not constant; it is a function of the separation distance between the two charges. If either the test charge or the source charge (or both) move, then $\vec{\text{r}}$ changes, and so does the force. An immediate consequence of this is that direct application of Newton’s laws with this force can be mathematically difficult, depending on the specific problem at hand. It can (usually) be done, but we almost always look for easier methods of calculating whatever physical quantity we are of interest. (Conservation of energy is the most common choice.)

Confirm these. They mention the topic, and the statement may be incomplete.

Unsure `b960384dcebb3ad6`, 5.3 Coulomb's Law: Coulomb's Law. Coulomb’s law: mathematical equation calculating the electrostatic force vector between two charged particles

## Q41. What is electric flux?

Section: 6.1 Electric Flux
Also acceptable: 6.2 Explaining Gauss's Law
Answer confidence: unsure
Why the primary chunk: Opens the definition of flux. Confirm the electric-flux definition, not only the general idea of flux, is here.
Primary answer chunk: 48a96badb7607748

Chunk `48a96badb7607748`, primary, 6.1 Electric Flux, prose

Learning objectives

By the end of this section, you will be able to:

- Define the concept of flux
- Describe electric flux
- Calculate electric flux for a given situation

The concept of flux describes how much of something goes through a given area. More formally, it is the dot product of a vector field (in this chapter, the electric field) with an area. You may conceptualize the flux of an electric field as a measure of the number of electric field lines passing through an area (Figure 6.3). The larger the area, the more field lines go through it and, hence, the greater the flux; similarly, the stronger the electric field is (represented by a greater density of lines), the greater the flux. On the other hand, if the area is rotated so that the plane is aligned with the field lines, none will pass through and there will be no flux.

Figure 6.3. The flux of an electric field through the shaded area captures information about the “number” of electric field lines passing through the area. The numerical value of the electric flux depends on the magnitudes of the electric field and the area, as well as the relative orientation of the area with respect to the direction of the electric field.

A macroscopic analogy that might help you imagine this is to put a hula hoop in a flowing river. As you change the angle of the hoop relative to the direction of the current, more or less of the flow will go through the hoop. Similarly, the amount of flow through the hoop depends on the strength of the current and the size of the hoop. Again, flux is a general concept; we can also use it to describe the amount of sunlight hitting a solar panel or the amount of energy a telescope receives from a distant star, for example.

To quantify this idea, Figure 6.4(a) shows a planar surface $S_{1}$ of area $A_{1}$ that is perpendicular to the uniform electric field $\vec{\text{E}}=E\hat{\text{y}}.$ If N field lines pass through $S_{1}$, then we know from the definition of electric field lines (Electric Charges and Fields) that $N\text{/}A_{1}\propto E,$ or $N\propto EA_{1}.$

The quantity $EA_{1}$ is the electric flux through $S_{1}$. We represent the electric flux through an open surface like $S_{1}$ by the symbol $\Phi$. Electric flux is a scalar quantity and has an SI unit of newton-meters squared per coulomb ( $\text{N}\cdot {\text{m}}^{2}\text{/C}$ ). Notice that $N\propto EA_{1}$ may also be written as $N\propto \Phi$, demonstrating that electric flux is a measure of the number of field lines crossing a surface.

Figure 6.4. (a) A planar surface $S_{1}$ of area $A_{1}$ is perpendicular to the electric field $E\hat{\text{j}}$. N field lines cross surface $S_{1}$. (b) A surface $S_{2}$ of area $A_{2}$ whose projection onto the xz-plane is $S_{1}$.The same number of field lines cross each surface.

Chunk `99e789a2e7444fa3`, also answers, 6.1 Electric Flux, definition

Electric Flux. electric flux: dot product of the electric field and the area through which it is passing

## Q42. What does Gauss's law say about the electric flux through a closed surface?

Section: 6.2 Explaining Gauss's Law
Also acceptable: 6.3 Applying Gauss's Law; 16.1 Maxwell's Equations and Electromagnetic Waves
Answer confidence: confident
Why the primary chunk: States Gauss's law: closed-surface flux equals enclosed charge over epsilon_0.
Primary answer chunk: 4a6bb984adfc703e

Chunk `4a6bb984adfc703e`, primary, 6.2 Explaining Gauss's Law, prose

Electric Field Lines Picture

An alternative way to see why the flux through a closed spherical surface is independent of the radius of the surface is to look at the electric field lines. Note that every field line from q that pierces the surface at radius $R_{1}$ also pierces the surface at $R_{2}$ (Figure 6.14).

Figure 6.14. Flux through spherical surfaces of radii $R_{1}$ and $R_{2}$ enclosing a charge q are equal, independent of the size of the surface, since all E-field lines that pierce one surface from the inside to outside direction also pierce the other surface in the same direction.

Therefore, the net number of electric field lines passing through the two surfaces from the inside to outside direction is equal. This net number of electric field lines, which is obtained by subtracting the number of lines in the direction from outside to inside from the number of lines in the direction from inside to outside gives a visual measure of the electric flux through the surfaces.

You can see that if no charges are included within a closed surface, then the electric flux through it must be zero. A typical field line enters the surface at $dA_{1}$ and leaves at $dA_{2}.$ Every line that enters the surface must also leave that surface. Hence the net “flow” of the field lines into or out of the surface is zero (Figure 6.15(a)). The same thing happens if charges of equal and opposite sign are included inside the closed surface, so that the total charge included is zero (part (b)). A surface that includes the same amount of charge has the same number of field lines crossing it, regardless of the shape or size of the surface, as long as the surface encloses the same amount of charge (part (c)).

Figure 6.15. Understanding the flux in terms of field lines. (a) The electric flux through a closed surface due to a charge outside that surface is zero. (b) Charges are enclosed, but because the net charge included is zero, the net flux through the closed surface is also zero. (c) The shape and size of the surfaces that enclose a charge does not matter because all surfaces enclosing the same charge have the same flux.

Statement of Gauss's Law

Gauss’s law generalizes this result to the case of any number of charges and any location of the charges in the space inside the closed surface. According to Gauss’s law, the flux of the electric field $\vec{\text{E}}$ through any closed surface, also called a Gaussian surface, is equal to the net charge enclosed $(q_{\text{enc}})$ divided by the permittivity of free space $(\epsilon _{0})$:

$$
\Phi _{\text{Closed Surface}}=\frac{q_{\text{enc}}}{\epsilon _{0}}.
$$

This equation holds for charges of either sign, because we define the area vector of a closed surface to point outward. If the enclosed charge is negative (see Figure 6.16(b)), then the flux through either $S\,\text{or}\,S'$ is negative.

## Q43. Why is the electric field zero throughout the interior of a conductor that has settled into electrostatic equilibrium?

Section: 6.4 Conductors in Electrostatic Equilibrium
Answer confidence: confident
Why the primary chunk: Heading and argument: the electric field inside a conductor vanishes.
Primary answer chunk: f5ad45dba9c1a0e7

Chunk `f5ad45dba9c1a0e7`, primary, 6.4 Conductors in Electrostatic Equilibrium, prose

Learning objectives

By the end of this section, you will be able to:
- Describe the electric field within a conductor at equilibrium
- Describe the electric field immediately outside the surface of a charged conductor at equilibrium
- Explain why if the field is not as described in the first two objectives, the conductor is not at equilibrium

So far, we have generally been working with charges occupying a volume within an insulator. We now study what happens when free charges are placed on a conductor. Generally, in the presence of a (generally external) electric field, the free charge in a conductor redistributes and very quickly reaches electrostatic equilibrium. The resulting charge distribution and its electric field have many interesting properties, which we can investigate with the help of Gauss’s law.

The Electric Field inside a Conductor Vanishes

If an electric field is present inside a conductor, it exerts forces on the free electrons (also called conduction electrons), which are electrons in the material that are not bound to an atom. These free electrons then accelerate. However, moving charges by definition means nonstatic conditions, contrary to our assumption. Therefore, when electrostatic equilibrium is reached, the charge is distributed in such a way that the electric field inside the conductor vanishes.

If you place a piece of a metal near a positive charge, the free electrons in the metal are attracted to the external positive charge and migrate freely toward that region. The region the electrons move to then has an excess of electrons over the protons in the atoms and the region from where the electrons have migrated has more protons than electrons. Consequently, the metal develops a negative region near the charge and a positive region at the far end (Figure 6.34). As we saw in the preceding chapter, this separation of equal magnitude and opposite type of electric charge is called polarization. If you remove the external charge, the electrons migrate back and neutralize the positive region.

Figure 6.34. Polarization of a metallic sphere by an external point charge $+q$. The near side of the metal has an opposite surface charge compared to the far side of the metal. The sphere is said to be polarized. When you remove the external charge, the polarization of the metal also disappears.

The polarization of the metal happens only in the presence of external charges. You can think of this in terms of electric fields. The external charge creates an external electric field. When the metal is placed in the region of this electric field, the electrons and protons of the metal experience electric forces due to this external electric field, but only the conduction electrons are free to move in the metal over macroscopic distances. The movement of the conduction electrons leads to the polarization, which creates an induced electric field in addition to the external electric field (Figure 6.35). The net electric field is a vector sum of the fields of $+q$ and the surface charge densities $-\sigma _{A}$ and $+\sigma _{B}.$ This means that the net field inside the conductor is different from the field outside the conductor.

Figure 6.35. In the presence of an external charge q, the charges in a metal redistribute. The electric field at any point has three contributions, from $+q$ and the induced charges $-\sigma _{A}$ and $+\sigma _{B}.$ Note that the surface charge distribution will not be uniform in this case.

The redistribution of charges is such that the sum of the three contributions at any point P inside the conductor is

$$
{\vec{\text{E}}}_{P}={\vec{\text{E}}}_{q}+{\vec{\text{E}}}_{B}+{\vec{\text{E}}}_{A}=\vec{0}.
$$

Now, thanks to Gauss’s law, we know that there is no net charge enclosed by a Gaussian surface that is solely within the volume of the conductor at equilibrium. That is, $q_{\text{enc}}=0$ and hence

$$
{\vec{\text{E}}}_{\text{net}}=\vec{0}\,(\text{at points inside a conductor}). \tag{6.13}
$$

Charge on a Conductor

Chunk `122c2c5a5e3e7e1b`, also answers, 6.4 Conductors in Electrostatic Equilibrium, prose

- The electric field inside a conductor vanishes.
- Any excess charge placed on a conductor resides entirely on the surface of the conductor.
- The electric field is perpendicular to the surface of a conductor everywhere on that surface.
- The magnitude of the electric field just above the surface of a conductor is given by $E=\frac{\sigma }{\epsilon _{0}}$.

Key Equations

Table 6.1

Definition of electric flux, for uniform electric field | $\Phi =\vec{\text{E}}\cdot \vec{\text{A}}\to EA\,\cos \,\theta$
Electric flux through an open surface | $\Phi =\int _{S}\,\vec{\text{E}}\cdot \hat{\text{n}}\,dA=\int _{S}\,\vec{\text{E}}\cdot d\vec{\text{A}}$
Electric flux through a closed surface | $\Phi =\oint _{S}\,\vec{\text{E}}\cdot \hat{\text{n}}\,dA=\oint _{S}\,\vec{\text{E}}\cdot d\vec{\text{A}}$
Gauss’s law | $\Phi =\oint _{S}\,\vec{\text{E}}\cdot \hat{\text{n}}\,dA=\frac{q_{\text{enc}}}{\epsilon _{0}}$
Gauss’s Law for systems with symmetry | $\Phi =\oint _{S}\,\vec{\text{E}}\cdot \hat{\text{n}}\,dA=E\oint _{S}\,dA=EA=\frac{q_{\text{enc}}}{\epsilon _{0}}$
The magnitude of the electric field just outside the surface of a conductor | $E=\frac{\sigma }{\epsilon _{0}}$

Conceptual Questions

## Q44. What does a voltage, or potential difference, between two points tell me about the work per charge?

Section: 7.2 Electric Potential and Potential Difference
Also acceptable: 7.3 Calculations of Electric Potential
Answer confidence: confident
Why the primary chunk: Defines potential difference as Delta U / q.
Primary answer chunk: 8399193e6461f414

Chunk `8399193e6461f414`, primary, 7.2 Electric Potential and Potential Difference, prose

Learning objectives

By the end of this section, you will be able to:
- Define electric potential, voltage, and potential difference
- Define the electron-volt
- Calculate electric potential and potential difference from potential energy and electric field
- Describe systems in which the electron-volt is a useful unit
- Apply conservation of energy to electric systems

Recall that earlier we defined electric field to be a quantity independent of the test charge in a given system, which would nonetheless allow us to calculate the force that would result on an arbitrary test charge. (The default assumption in the absence of other information is that the test charge is positive.) We briefly defined a field for gravity, but gravity is always attractive, whereas the electric force can be either attractive or repulsive. Therefore, although potential energy is perfectly adequate in a gravitational system, it is convenient to define a quantity that allows us to calculate the work on a charge independent of the magnitude of the charge. Calculating the work directly may be difficult, since $W=\vec{\text{F}}\cdot \vec{\text{d}}$ and the direction and magnitude of $\vec{\text{F}}$ can be complex for multiple charges, for odd-shaped objects, and along arbitrary paths. But we do know that because $\vec{\text{F}}=q\vec{\text{E}}$, the work, and hence $\Delta U,$ is proportional to the test charge q. To have a physical quantity that is independent of test charge, we define electric potential V (or simply potential, since electric is understood) to be the potential energy per unit charge:

The electric potential energy per unit charge is

$$
V=\frac{U}{q}. \tag{7.4}
$$

Since U is proportional to q, the dependence on q cancels. Thus, V does not depend on q. The change in potential energy $\Delta U$ is crucial, so we are concerned with the difference in potential or potential difference $\Delta V$ between two points, where

$$
\Delta V=V_{B}-V_{A}=\frac{\Delta U}{q}.
$$

The electric potential difference between points A and B, $V_{B}-V_{A},$ is defined to be the change in potential energy of a charge q moved from A to B, divided by the charge. Units of potential difference are joules per coulomb, given the name volt (V) after Alessandro Volta.

$$
1\,\text{V}=1\,\text{J/C}
$$

The familiar term voltage is the common name for electric potential difference. Keep in mind that whenever a voltage is quoted, it is understood to be the potential difference between two points. For example, every battery has two terminals, and its voltage is the potential difference between them. More fundamentally, the point you choose to be zero volts is arbitrary. This is analogous to the fact that gravitational potential energy has an arbitrary zero, such as sea level or perhaps a lecture hall floor. It is worthwhile to emphasize the distinction between potential difference and electrical potential energy.

The relationship between potential difference (or voltage) and electrical potential energy is given by

$$
\Delta V=\frac{\Delta U}{q}\,\text{or}\,\Delta U=q\Delta V. \tag{7.5}
$$

Voltage is not the same as energy. Voltage is the energy per unit charge. Thus, a motorcycle battery and a car battery can both have the same voltage (more precisely, the same potential difference between battery terminals), yet one stores much more energy than the other because $\Delta U=q\Delta V.$ The car battery can move more charge than the motorcycle battery, although both are 12-V batteries.

Chunk `344f61e794ccaab3`, also answers, 7.2 Electric Potential and Potential Difference, definition

Electric Potential and Potential Difference. electric potential difference: the change in potential energy of a charge q moved between two points, divided by the charge.

## Q45. What is the capacitance of a parallel-plate capacitor?

Section: 8.1 Capacitors and Capacitance
Answer confidence: confident
Why the primary chunk: Derives C=epsilon_0 A/d for a parallel-plate capacitor.
Primary answer chunk: 9cb80164a335c968

Chunk `9cb80164a335c968`, primary, 8.1 Capacitors and Capacitance, example

$$
E=\frac{\sigma }{\epsilon _{0}},
$$

where the constant $\epsilon _{0}$ is the permittivity of free space, $\epsilon _{0}=8.85\,\times \,{10}^{-12}\,\text{F/m}.$ The SI unit of F/m is equivalent to ${\text{C}}^{2}\text{/}\text{N}\cdot {\text{m}}^{2}.$ Since the electrical field $\vec{E}$ between the plates is uniform, the potential difference between the plates is

$$
V=Ed=\frac{\sigma d}{\epsilon _{0}}=\frac{Qd}{\epsilon _{0}A}.
$$

Therefore Equation 8.1 gives the capacitance of a parallel-plate capacitor as

$$
C=\frac{Q}{V}=\frac{Q}{Qd\text{/}\epsilon _{0}A}=\epsilon _{0}\frac{A}{d}. \tag{8.3}
$$

Notice from this equation that capacitance is a function only of the geometry and what material fills the space between the plates (in this case, vacuum) of this capacitor. In fact, this is true not only for a parallel-plate capacitor, but for all capacitors: The capacitance is independent of Q or V. If the charge changes, the potential changes correspondingly so that Q/V remains constant.

Example 8.1

Capacitance and Charge Stored in a Parallel-Plate Capacitor
(a) What is the capacitance of an empty parallel-plate capacitor with metal plates that each have an area of $1.00\,{\text{m}}^{2}$, separated by 1.00 mm? (b) How much charge is stored in this capacitor if a voltage of $3.00\,\times \,{10}^{3}\,\text{V}$ is applied to it?

Strategy
Finding the capacitance C is a straightforward application of Equation 8.3. Once we find C, we can find the charge stored by using Equation 8.1.

Solution

1. Entering the given values into Equation 8.3 yields $$ C=\epsilon _{0}\frac{A}{d}=(8.85\,\times \,{10}^{-12}\,\frac{\text{F}}{\text{m}})\,\frac{1.00\,{\text{m}}^{2}}{1.00\,\times \,{10}^{-3}\,\text{m}}=8.85\,\times \,{10}^{-9}\,\text{F}=8.85\,\text{nF}. $$ This small capacitance value indicates how difficult it is to make a device with a large capacitance.
2. Inverting Equation 8.1 and entering the known values into this equation gives $$ Q=CV=(8.85\,\times \,{10}^{-9}\,\text{F})(3.00\,\times \,{10}^{3}\,\text{V})=26.6\,\mu \text{C}. $$

Significance
This charge is only slightly greater than those found in typical static electricity applications. Since air breaks down (becomes conductive) at an electrical field strength of about 3.0 MV/m, much more charge can be stored on this capacitor by increasing the voltage.

## Q46. When two capacitors are wired so the same charge has to pass through both, how do their capacitances combine?

Section: 8.2 Capacitors in Series and in Parallel
Answer confidence: confident
Why the primary chunk: States the series rule 1/Cs = 1/C1 + 1/C2, the same-charge wiring.
Primary answer chunk: ea96c90f192aba46

Chunk `ea96c90f192aba46`, primary, 8.2 Capacitors in Series and in Parallel, example

$$
\frac{1}{C_{\text{S}}}=\frac{1}{C_{1}}+\frac{1}{C_{2}}+\frac{1}{C_{3}}.
$$

This expression can be generalized to any number of capacitors in a series network.

For capacitors connected in a series combination, the reciprocal of the equivalent capacitance is the sum of reciprocals of individual capacitances:

$$
\frac{1}{C_{\text{S}}}=\frac{1}{C_{1}}+\frac{1}{C_{2}}+\frac{1}{C_{3}}+\cdots. \tag{8.7}
$$

Example 8.4

Equivalent Capacitance of a Series Network
Find the total capacitance for three capacitors connected in series, given their individual capacitances are $1.000\,\mu \text{F}$, $5.000\,\mu \text{F}$, and $8.000\,\mu \text{F}$.

Strategy
Because there are only three capacitors in this network, we can find the equivalent capacitance by using Equation 8.7 with three terms.

Solution
We enter the given capacitances into Equation 8.7:

$$
\begin{aligned}\frac{1}{C_{\text{S}}} & = & \frac{1}{C_{1}}+\frac{1}{C_{2}}+\frac{1}{C_{3}} \\ & = & \frac{1}{1.000\,\mu \text{F}}+\frac{1}{5.000\,\mu \text{F}}+\frac{1}{8.000\,\mu \text{F}} \\ \frac{1}{C_{\text{S}}} & = & \frac{1.325}{\mu \text{F}}.\end{aligned}
$$

Now we invert this result and obtain $C_{\text{S}}=\frac{\mu \text{F}}{1.325}=0.755\,\mu \text{F}.$

Significance
Note that in a series network of capacitors, the equivalent capacitance is always less than the smallest individual capacitance in the network.

The Parallel Combination of Capacitors

A parallel combination of three capacitors, with one plate of each capacitor connected to one side of the circuit and the other plate connected to the other side, is illustrated in Figure 8.12(a). Since the capacitors are connected in parallel, they all have the same voltage V across their plates. However, each capacitor in the parallel network may store a different charge. To find the equivalent capacitance $C_{\text{P}}$ of the parallel network, we note that the total charge Q stored by the network is the sum of all the individual charges:

$$
Q=Q_{1}+Q_{2}+Q_{3}.
$$

On the left-hand side of this equation, we use the relation $Q=C_{\text{P}}V$, which holds for the entire network. On the right-hand side of the equation, we use the relations $Q_{1}=C_{1}V,Q_{2}=C_{2}V,$ and $Q_{3}=C_{3}V$ for the three capacitors in the network. In this way we obtain

$$
C_{\text{P}}V=C_{1}V+C_{2}V+C_{3}V.
$$

This equation, when simplified, is the expression for the equivalent capacitance of the parallel network of three capacitors:

$$
C_{\text{P}}=C_{1}+C_{2}+C_{3}.
$$

This expression is easily generalized to any number of capacitors connected in parallel in the network.

## Q47. What is electrical resistivity?

Section: 9.3 Resistivity and Resistance
Answer confidence: confident
Why the primary chunk: Defines resistivity rho as the reciprocal of conductivity. The glossary states the same term.
Primary answer chunk: 29df7a1164048248

Chunk `29df7a1164048248`, primary, 9.3 Resistivity and Resistance, prose

Learning objectives

By the end of this section, you will be able to:
- Differentiate between resistance and resistivity
- Define the term conductivity
- Describe the electrical component known as a resistor
- State the relationship between resistance of a resistor and its length, cross-sectional area, and resistivity
- State the relationship between resistivity and temperature

What drives current? We can think of various devices—such as batteries, generators, wall outlets, and so on—that are necessary to maintain a current. All such devices create a potential difference and are referred to as voltage sources. When a voltage source is connected to a conductor, it applies a potential difference V that creates an electrical field. The electrical field, in turn, exerts force on free charges, causing current. The amount of current depends not only on the magnitude of the voltage, but also on the characteristics of the material that the current is flowing through. The material can resist the flow of the charges, and the measure of how much a material resists the flow of charges is known as the resistivity. This resistivity is crudely analogous to the friction between two materials that resists motion.

Resistivity

When a voltage is applied to a conductor, an electrical field $\vec{E}$ is created, and charges in the conductor feel a force due to the electrical field. The current density $\vec{J}$ that results depends on the electrical field and the properties of the material. This dependence can be very complex. In some materials, including metals at a given temperature, the current density is approximately proportional to the electrical field. In these cases, the current density can be modeled as

$$
\vec{J}=\sigma \vec{E},
$$

where $\sigma$ is the electrical conductivity. The electrical conductivity is analogous to thermal conductivity and is a measure of a material’s ability to conduct or transmit electricity. Conductors have a higher electrical conductivity than insulators. Since the electrical conductivity is $\sigma =J\text{/}E$, the units are

$$
\sigma =\frac{[J]}{[E]}=\frac{{\text{A/m}}^{2}}{\text{V/m}}=\frac{\text{A}}{\text{V}\cdot \text{m}}.
$$

Here, we define a unit named the ohm with the Greek symbol uppercase omega, $\Omega$. The unit is named after Georg Simon Ohm, whom we will discuss later in this chapter. The $\Omega$ is used to avoid confusion with the number 0. One ohm equals one volt per amp: $1\,\Omega \,=1\,\text{V/A}$. The units of electrical conductivity are therefore $(\,\Omega \,\cdot \text{m})^{-1}$.

Conductivity is an intrinsic property of a material. Another intrinsic property of a material is the resistivity, or electrical resistivity. The resistivity of a material is a measure of how strongly a material opposes the flow of electrical current. The symbol for resistivity is the lowercase Greek letter rho, $\rho$, and resistivity is the reciprocal of electrical conductivity:

$$
\rho =\frac{1}{\sigma }.
$$

The unit of resistivity in SI units is the ohm-meter $(\,\Omega \,\cdot \text{m})$. We can define the resistivity in terms of the electrical field and the current density,

$$
\rho =\frac{E}{J}. \tag{9.6}
$$

The greater the resistivity, the larger the field needed to produce a given current density. The lower the resistivity, the larger the current density produced by a given electrical field. Good conductors have a high conductivity and low resistivity. Good insulators have a low conductivity and a high resistivity. Table 9.1 lists resistivity and conductivity values for various materials.

Table 9.1. Resistivities and Conductivities of Various Materials at 20 °C

Chunk `cbe5e535b58790db`, also answers, 9.3 Resistivity and Resistance, definition

Resistivity and Resistance. resistivity: intrinsic property of a material, independent of its shape or size, directly proportional to the resistance, denoted by $\rho$

## Q48. For an ordinary metal held at steady temperature, how are the current through it and the voltage across it related?

Section: 9.4 Ohm's Law
Answer confidence: confident
Why the primary chunk: States Ohm's law V=IR.
Primary answer chunk: 4a5714c9c6ef9a75

Chunk `4a5714c9c6ef9a75`, primary, 9.4 Ohm's Law, example

In this experiment, the voltage applied across the resistor varies from -10.00 to +10.00 V, by increments of 1.00 V. The current through the resistor and the voltage across the resistor are measured. A plot is made of the voltage versus the current, and the result is approximately linear. The slope of the line is the resistance, or the voltage divided by the current. This result is known as Ohm’s law:

$$
V=IR, \tag{9.11}
$$

where V is the voltage measured in volts across the object in question, I is the current measured through the object in amps, and R is the resistance in units of ohms. As stated previously, any device that shows a linear relationship between the voltage and the current is known as an ohmic device. A resistor is therefore an ohmic device.

Example 9.8

Measuring Resistance
A carbon resistor at room temperature $(20\,^{\circ}\text{C})$ is attached to a 9.00-V battery and the current measured through the resistor is 3.00 mA. (a) What is the resistance of the resistor measured in ohms? (b) If the temperature of the resistor is increased to $60\,^{\circ}\text{C}$ by heating the resistor, what is the current through the resistor?

Strategy
(a) The resistance can be found using Ohm’s law. Ohm’s law states that $V=IR$, so the resistance can be found using $R=V\text{/}I$.

(b) First, the resistance is temperature dependent so the new resistance after the resistor has been heated can be found using $R=R_{0}(1+\alpha \Delta T)$. The current can be found using Ohm’s law in the form $I=V\text{/}R$.

Solution

1. Using Ohm’s law and solving for the resistance yields the resistance at room temperature: $$ R=\frac{V}{I}=\frac{9.00\,\text{V}}{3.00\,\times \,{10}^{-3}\,\text{A}}=3.00\,\times \,{10}^{3}\,\Omega \,=3.00\,\text{k}\,\Omega. $$
2. The resistance at $60\,^{\circ}\text{C}$ can be found using $R=R_{0}(1+\alpha \Delta T)$ where the temperature coefficient for carbon is $\alpha =-0.0005$. $R=R_{0}(1+\alpha \Delta T)=3.00\,\times \,{10}^{3}(1-0.0005(60\,^{\circ}\text{C}-20\,^{\circ}\text{C}))=2.94\,\text{k}\,\Omega$. The current through the heated resistor is $$ I=\frac{V}{R}=\frac{9.00\,\text{V}}{2.94\,\times \,{10}^{3}\,\Omega \,}=3.06\,\times \,{10}^{-3}\text{A}=3.06\,\text{mA}. $$

Significance
A change in temperature of $40\,^{\circ}\text{C}$ resulted in a 2.00% change in current. This may not seem like a very great change, but changing electrical characteristics can have a strong effect on the circuits. For this reason, many electronic appliances, such as computers, contain fans to remove the heat dissipated by components in the electric circuits.

Chunk `98bec2a500764200`, also answers, 9.4 Ohm's Law, definition

Ohm's Law. Ohm’s law: empirical relation stating that the current I is proportional to the potential difference V; it is often written as $V=IR$, where R is the resistance

## Q49. Why does a resistor warm up when current flows through it?

Section: 9.5 Electrical Energy and Power
Also acceptable: 9.2 Model of Conduction in Metals
Answer confidence: confident
Why the primary chunk: Explains warming as electron kinetic energy converted to thermal energy in collisions.
Primary answer chunk: e086d1f698721a57

Chunk `e086d1f698721a57`, primary, 9.5 Electrical Energy and Power, prose

Learning objectives

By the end of this section, you will be able to:
- Express electrical power in terms of the voltage and the current
- Describe the power dissipated by a resistor in an electric circuit
- Calculate the energy efficiency and cost effectiveness of appliances and equipment

In an electric circuit, electrical energy is continuously converted into other forms of energy. For example, when a current flows in a conductor, electrical energy is converted into thermal energy within the conductor. The electrical field, supplied by the voltage source, accelerates the free electrons, increasing their kinetic energy for a short time. This increased kinetic energy is converted into thermal energy through collisions with the ions of the lattice structure of the conductor. In Work and Kinetic Energy, we defined power as the rate at which work is done by a force measured in watts. Power can also be defined as the rate at which energy is transferred. In this section, we discuss the time rate of energy transfer, or power, in an electric circuit.

Power in Electric Circuits

Power is associated by many people with electricity. Power transmission lines might come to mind. We also think of light bulbs in terms of their power ratings in watts. What is the expression for electric power?

Let us compare a 25-W bulb with a 60-W bulb (Figure 9.23(a)). The 60-W bulb glows brighter than the 25-W bulb. Although it is not shown, a 60-W light bulb is also warmer than the 25-W bulb. The heat and light is produced from the conversion of electrical energy. The kinetic energy lost by the electrons in collisions is converted into the internal energy of the conductor and radiation. How are voltage, current, and resistance related to electric power?

Figure 9.23. (a) Pictured above are two incandescent bulbs: a 25-W bulb (left) and a 60-W bulb (right). The 60-W bulb provides a higher intensity light than the 25-W bulb. The electrical energy supplied to the light bulbs is converted into heat and light. (b) This compact fluorescent light (CFL) bulb puts out the same intensity of light as the 60-W bulb, but at 1/4 to 1/10 the input power. (credit a: modification of works by “Dickbauch”/Wikimedia Commons and Greg Westfall; credit b: modification of work by “dbgg1979”/Flickr)

To calculate electric power, consider a voltage difference existing across a material (Figure 9.24). The electric potential $V_{1}$ is higher than the electric potential at $V_{2}$, and the voltage difference is $\Delta V=V_{2}-V_{1}$. As discussed in Electric Potential, an electrical field exists between the two potentials, which points from the higher potential to the lower potential. Recall that the electrical potential is defined as the potential energy per charge, $V=U\text{/}q$, and the charge $Q$ loses potential energy moving through the potential difference.

Figure 9.24. When there is a potential difference across a conductor, an electrical field is present that points in the direction from the higher potential to the lower potential.

## Q50. State Kirchhoff's junction rule and loop rule.

Section: 10.3 Kirchhoff's Rules
Answer confidence: confident
Why the primary chunk: States both rules. Each glossary chunk states one of them.
Primary answer chunk: 8bb0e27a4a58802c

Chunk `8bb0e27a4a58802c`, primary, 10.3 Kirchhoff's Rules, prose

Learning objectives

By the end of this section, you will be able to:
- State Kirchhoff’s junction rule
- State Kirchhoff’s loop rule
- Analyze complex circuits using Kirchhoff’s rules

We have just seen that some circuits may be analyzed by reducing a circuit to a single voltage source and an equivalent resistance. Many complex circuits cannot be analyzed with the series-parallel techniques developed in the preceding sections. In this section, we elaborate on the use of Kirchhoff’s rules to analyze more complex circuits. For example, the circuit in Figure 10.19 is known as a multi-loop circuit, which consists of junctions. A junction, also known as a node, is a connection of three or more wires. In this circuit, the previous methods cannot be used, because not all the resistors are in clear series or parallel configurations that can be reduced. Give it a try. The resistors $R_{1}$ and $R_{2}$ are in series and can be reduced to an equivalent resistance. The same is true of resistors $R_{4}$ and $R_{5}$. But what do you do then?

Even though this circuit cannot be analyzed using the methods already learned, two circuit analysis rules can be used to analyze any circuit, simple or complex. The rules are known as Kirchhoff’s rules, after their inventor Gustav Kirchhoff (1824–1887).

Figure 10.19. This circuit cannot be reduced to a combination of series and parallel connections. However, we can use Kirchhoff’s rules to analyze it.

- Kirchhoff’s first rule—the junction rule. The sum of all currents entering a junction must equal the sum of all currents leaving the junction:

$$ \sum I_{\text{in}}=\sum I_{\text{out}}. \tag{10.4} $$

- Kirchhoff’s second rule—the loop rule. The algebraic sum of changes in potential around any closed circuit path (loop) must be zero:

$$ \sum V=0. \tag{10.5} $$

We now provide explanations of these two rules, followed by problem-solving hints for applying them and a worked example that uses them.

Kirchhoff's First Rule

Kirchhoff’s first rule (the junction rule) applies to the charge entering and leaving a junction (Figure 10.20). As stated earlier, a junction, or node, is a connection of three or more wires. Current is the flow of charge, and charge is conserved; thus, whatever charge flows into the junction must flow out.

Figure 10.20. Charge must be conserved, so the sum of currents into a junction must be equal to the sum of currents out of the junction.

Although it is an over-simplification, an analogy can be made with water pipes connected in a plumbing junction. If the wires in Figure 10.20 were replaced by water pipes, and the water was assumed to be incompressible, the volume of water flowing into the junction must equal the volume of water flowing out of the junction.

Chunk `f17495fac8a2bcac`, also answers, 10.3 Kirchhoff's Rules, definition

Kirchhoff's Rules. junction rule: sum of all currents entering a junction must equal the sum of all currents leaving the junction

Chunk `2f528fb85895946e`, also answers, 10.3 Kirchhoff's Rules, definition

Kirchhoff's Rules. loop rule: algebraic sum of changes in potential around any closed circuit path (loop) must be zero

## Q51. Why does the current in a circuit with a resistor and a capacitor die away after the switch is thrown, instead of staying constant?

Section: 10.5 RC Circuits
Answer confidence: unsure
Why the primary chunk: Writes the exponential charge on an RC capacitor. Confirm it explains why the current dies away rather than only the charging formula.
Primary answer chunk: 3604d2bc546b6ba9

Chunk `3604d2bc546b6ba9`, primary, 10.5 RC Circuits, prose

$$
q(t)=C\epsilon (1-e^{-\frac{t}{RC}})=Q(1-e^{-\frac{t}{\tau }}). \tag{10.8}
$$

A graph of the charge on the capacitor versus time is shown in Figure 10.39(a). First note that as time approaches infinity, the exponential goes to zero, so the charge approaches the maximum charge $Q=C\epsilon$ and has units of coulombs. The units of RC are seconds, units of time. This quantity is known as the time constant:

$$
\tau =RC. \tag{10.9}
$$

At time $t=\tau =RC$, the charge is equal to $1-e^{-1}=1-0.368=0.632$ of the maximum charge $Q=C\epsilon$. Notice that the time rate change of the charge is the slope at a point of the charge versus time plot. The slope of the graph is large at time $t=0.0\,\text{s}$ and approaches zero as time increases.

As the charge on the capacitor increases, the current through the resistor decreases, as shown in Figure 10.39(b). The current through the resistor can be found by taking the time derivative of the charge.

$$
\begin{aligned}I(t)=\frac{dq}{dt}=\frac{d}{dt}[C\epsilon (1-e^{-\frac{t}{RC}})], \\ I(t)=C\epsilon (\frac{1}{RC})e^{-\frac{t}{RC}}=\frac{\epsilon }{R}e^{-\frac{t}{RC}}=I_{o}e^{-\frac{t}{RC}},\end{aligned}
$$

$$
I(t)=I_{0}e^{-t\text{/}\tau }. \tag{10.10}
$$

At time $t=0.00\,\text{s}{},$ the current through the resistor is $I_{0}=\frac{\epsilon }{R}$. As time approaches infinity, the current approaches zero. At time $t=\tau$, the current through the resistor is $I(t=\tau )=I_{0}e^{-1}=0.368I_{0}.$

Figure 10.39. (a) Charge on the capacitor versus time as the capacitor charges. (b) Current through the resistor versus time. (c) Voltage difference across the capacitor. (d) Voltage difference across the resistor.

Figure 10.39(c) and Figure 10.39(d) show the voltage differences across the capacitor and the resistor, respectively. As the charge on the capacitor increases, the current decreases, as does the voltage difference across the resistor $V_{R}(t)=(I_{0}R)e^{-t\text{/}\tau }=\epsilon e^{-t\text{/}\tau }.$ The voltage difference across the capacitor increases as $V_{C}(t)=\epsilon (1-e^{-t\text{/}\tau }).$

Discharging a Capacitor

## Q52. Why does a charged particle in a uniform magnetic field move in a circle or a helix rather than a straight line?

Section: 11.3 Motion of a Charged Particle in a Magnetic Field
Answer confidence: confident
Why the primary chunk: Explains circular motion from the perpendicular velocity and a helix when there is also a parallel component.
Primary answer chunk: 1aa2cd4fcd7fd77b

Chunk `1aa2cd4fcd7fd77b`, primary, 11.3 Motion of a Charged Particle in a Magnetic Field, prose

Figure 11.8. A charged particle moving with a velocity not in the same direction as the magnetic field. The velocity component perpendicular to the magnetic field creates circular motion, whereas the component of the velocity parallel to the field moves the particle along a straight line. The pitch is the horizontal distance between two consecutive circles. The resulting motion is helical.

While the charged particle travels in a helical path, it may enter a region where the magnetic field is not uniform. In particular, suppose a particle travels from a region of strong magnetic field to a region of weaker field, then back to a region of stronger field. The particle may reflect back before entering the stronger magnetic field region. This is similar to a wave on a string traveling from a very light, thin string to a hard wall and reflecting backward. If the reflection happens at both ends, the particle is trapped in a so-called magnetic bottle.

Trapped particles in magnetic fields are found in the Van Allen radiation belts around Earth, which are part of Earth’s magnetic field. These belts were discovered by James Van Allen while trying to measure the flux of cosmic rays on Earth (high-energy particles that come from outside the solar system) to see whether this was similar to the flux measured on Earth. Van Allen found that due to the contribution of particles trapped in Earth’s magnetic field, the flux was much higher on Earth than in outer space. Aurorae, like the famous aurora borealis (northern lights) in the Northern Hemisphere (Figure 11.9), are beautiful displays of light emitted as ions recombine with electrons entering the atmosphere as they spiral along magnetic field lines. (The ions are primarily oxygen and nitrogen atoms that are initially ionized by collisions with energetic particles in Earth’s atmosphere.) Aurorae have also been observed on other planets, such as Jupiter and Saturn.

Figure 11.9. (a) The Van Allen radiation belts around Earth trap ions produced by cosmic rays striking Earth’s atmosphere. (b) The magnificent spectacle of the aurora borealis, or northern lights, glows in the northern sky above Bear Lake near Eielson Air Force Base, Alaska. Shaped by Earth’s magnetic field, this light is produced by glowing molecules and ions of oxygen and nitrogen. (credit b: modification of work by USAF Senior Airman Joshua Strang)

Chunk `befb0aa1c01acc8f`, also answers, 11.3 Motion of a Charged Particle in a Magnetic Field, definition

Motion of a Charged Particle in a Magnetic Field. helical motion: superposition of circular motion with a straight-line motion that is followed by a charged particle moving in a region of magnetic field at an angle to the field

## Q53. How do I find the magnetic field that a short piece of current-carrying wire produces at a nearby point?

Section: 12.1 The Biot-Savart Law
Answer confidence: confident
Why the primary chunk: States the Biot-Savart law for a current element.
Primary answer chunk: 6fbf082b92e1fb4d

Chunk `6fbf082b92e1fb4d`, primary, 12.1 The Biot-Savart Law, prose

Learning objectives

By the end of this section, you will be able to:
- Explain how to derive a magnetic field from an arbitrary current in a line segment
- Calculate magnetic field from the Biot-Savart law in specific geometries, such as a current in a line and a current in a circular arc

We have seen that mass produces a gravitational field and also interacts with that field. Charge produces an electric field and also interacts with that field. Since moving charge (that is, current) interacts with a magnetic field, we might expect that it also creates that field—and it does.

The equation used to calculate the magnetic field produced by a current is known as the Biot-Savart law. It is an empirical law named in honor of two scientists who investigated the interaction between a straight, current-carrying wire and a permanent magnet. This law enables us to calculate the magnitude and direction of the magnetic field produced by a current in a wire. The Biot-Savart law states that at any point P (Figure 12.2), the magnetic field $d\vec{B}$ due to an element $d\vec{l}$ of a current-carrying wire is given by

$$
d\vec{B}=\frac{\mu _{0}}{4\pi }\,\frac{Id\vec{l}\,\times \,\hat{r}}{r^{2}}. \tag{12.1}
$$

Figure 12.2. A current element $Id\vec{l}$ produces a magnetic field at point P given by the Biot-Savart law.

The constant $\mu _{0}$ is known as the permeability of free space and is exactly

$$
\mu _{0}=4\pi \,\times \,{10}^{-7}\text{T}\cdot \text{m/A} \tag{12.2}
$$

in the SI system. The infinitesimal wire segment $d\vec{l}$ is in the same direction as the current I (assumed positive), r is the distance from $d\vec{l}$ to P and $\hat{r}$ is a unit vector that points from $d\vec{l}$ to P, as shown in the figure.

The direction of $d\vec{B}$ is determined by applying the right-hand rule to the vector product $d\vec{l}\,\times \,\hat{r}.$ The magnitude of $d\vec{B}$ is

$$
dB=\frac{\mu _{0}}{4\pi }\,\frac{I\,dl\,\sin \,\theta }{r^{2}} \tag{12.3}
$$

where $\theta$ is the angle between $d\vec{l}$ and $\hat{r}.$ Notice that if $\theta =0,$ then $d\vec{B}=\vec{0}.$ The field produced by a current element $Id\vec{l}$ has no component parallel to $d\vec{l}.$

The magnetic field due to a finite length of current-carrying wire is found by integrating Equation 12.3 along the wire, giving us the usual form of the Biot-Savart law.

The magnetic field $\vec{B}$ due to a current-carrying wire is found by

$$
\vec{B}=\frac{\mu _{0}}{4\pi }\int_{\text{wire}}\frac{I\,d\vec{l}\,\times \,\hat{r}}{r^{2}}. \tag{12.4}
$$

Since this is a vector integral, contributions from different current elements may not point in the same direction. Consequently, the integral is often difficult to evaluate, even for fairly simple geometries. The following strategy may be helpful.

Confirm these. They mention the topic, and the statement may be incomplete.

Unsure `a113d0cc4da9fc83`, 12.1 The Biot-Savart Law: The Biot-Savart Law. Biot-Savart law: an equation giving the magnetic field at a point produced by a current-carrying wire

## Q54. What is the magnetic field of a long straight wire carrying a steady current?

Section: 12.2 Magnetic Field Due to a Thin Straight Wire
Answer confidence: confident
Why the primary chunk: States B=mu_0 I/(2 pi R) for a long straight wire.
Primary answer chunk: 8eae5a1a1128faee

Chunk `8eae5a1a1128faee`, primary, 12.2 Magnetic Field Due to a Thin Straight Wire, prose

Summary

- The strength of the magnetic field created by current in a long straight wire is given by $B=\frac{\mu _{0}I}{2\pi R}$ (long straight wire) where I is the current, R is the shortest distance to the wire, and the constant $\mu _{0}=4\pi \,\times \,{10}^{-7}\,\text{T}\cdot \text{m/s}$ is the permeability of free space.
- The direction of the magnetic field created by a long straight wire is given by right-hand rule 2 (RHR-2): Point the thumb of the right hand in the direction of current, and the fingers curl in the direction of the magnetic field loops created by it.

## Q55. What is Ampere's law?

Section: 12.5 Ampère's Law
Also acceptable: 12.6 Solenoids and Toroids; 16.1 Maxwell's Equations and Electromagnetic Waves
Answer confidence: unsure
Why the primary chunk: Strategy step equates the loop integral of B to mu_0 times enclosed current. Confirm the law is stated here and not only applied in the example.
Primary answer chunk: 42a33ad597492f2c

Chunk `42a33ad597492f2c`, primary, 12.5 Ampère's Law, example

Problem-solving strategy: Ampère's Law

To calculate the magnetic field created from current in wire(s), use the following steps:

1. Identify the symmetry of the current in the wire(s). If there is no symmetry, use the Biot-Savart law to determine the magnetic field.
2. Determine the direction of the magnetic field created by the wire(s) by right-hand rule 2.
3. Choose a path loop where the magnetic field is either constant or zero.
4. Calculate the current inside the loop.
5. Calculate the line integral $\oint \vec{B}\cdot d\vec{l}$ around the closed loop.
6. Equate $\oint \vec{B}\cdot d\vec{l}$ with $\mu _{0}I_{\text{enc}}$ and solve for $\vec{B}.$

Example 12.6

Using Ampère’s Law to Calculate the Magnetic Field Due to a Wire
Use Ampère’s law to calculate the magnetic field due to a steady current I in an infinitely long, thin, straight wire as shown in Figure 12.15.

Figure 12.15. The possible components of the magnetic field B due to a current I, which is directed out of the page. The field has no radial component, so there is no radial contribution to the integral.

Strategy
Consider an arbitrary plane perpendicular to the wire, with the current directed out of the page. The possible magnetic field components in this plane, $B_{r}$ and $B_{\theta },$ are shown at arbitrary points on a circle of radius r centered on the wire. Since the field is cylindrically symmetric, neither $B_{r}$ nor $B_{\theta }$ varies with the position on this circle. Also from symmetry, the radial lines, if they exist, must be directed either all inward or all outward from the wire. This would mean, however, that there must be a net magnetic flux across an arbitrary cylinder concentric with the wire. However, because magnetic field lines are continuous, forming closed loops without a beginning or end (see the discussion in Magnetic Fields and Lines) the net magnetic flux through any closed test surface must be zero. We can therefore conclude that the radial component of the magnetic field must be zero. Therefore, we can apply Ampère’s law to the circular path as shown.

Solution
Over this path $\vec{B}$ is constant and parallel to $d\vec{l},$ so

$$
\oint \vec{B}\cdot d\vec{l}=B_{\theta }\oint dl=B_{\theta }(2\pi r).
$$

Thus Ampère’s law reduces to

$$
B_{\theta }(2\pi r)=\mu _{0}I.
$$

Finally, since $B_{\theta }$ is the only component of $\vec{B},$ we can drop the subscript and write

$$
B=\frac{\mu _{0}I}{2\pi r}.
$$

This agrees with the Biot-Savart calculation above.

Significance
Ampère’s law works well if you have a path to integrate over which $\vec{B}\cdot d\vec{l}$ has results that are easy to simplify. For the infinite wire, this works easily with a path that is circular around the wire so that the magnetic field factors out of the integration. If the path dependence looks complicated, you can always go back to the Biot-Savart law and use that to find the magnetic field.

Chunk `2ab18d224407dbc0`, also answers, 12.5 Ampère's Law, definition

Ampère's Law. Ampère’s law: physical law that states that the line integral of the magnetic field around an electric current is proportional to the current

## Q56. How does a changing magnetic flux through a loop produce an induced emf?

Section: 13.1 Faraday's Law
Also acceptable: 16.1 Maxwell's Equations and Electromagnetic Waves
Answer confidence: confident
Why the primary chunk: Writes Faraday's law, emf = -d(N Phi)/dt.
Primary answer chunk: 3abfbe03a8bd69bd

Chunk `3abfbe03a8bd69bd`, primary, 13.1 Faraday's Law, prose

Figure 13.4. The magnetic flux is the amount of magnetic field lines cutting through a surface area A defined by the unit area vector $\hat{n}.$ If the angle between the unit area $\hat{n}$ and magnetic field vector $\vec{B}$ are parallel or antiparallel, as shown in the diagram, the magnetic flux is the highest possible value given the values of area and magnetic field.

Part (a) of Figure 13.5 depicts a circuit and an arbitrary surface S that it bounds. Notice that S is an open surface. It can be shown that any open surface bounded by the circuit in question can be used to evaluate $\Phi _{\text{m}}.$ For example, $\Phi _{\text{m}}$ is the same for the various surfaces $S_{1},S_{2},\ldots$ of part (b) of the figure.

Figure 13.5. (a) A circuit bounding an arbitrary open surface S. The planar area bounded by the circuit is not part of S. (b) Three arbitrary open surfaces bounded by the same circuit. The value of $\Phi _{\text{m}}$ is the same for all these surfaces.

The SI unit for magnetic flux is the weber (Wb),

$$
1\,\text{Wb}=1\,\text{T}\cdot {\text{m}}^{2}.
$$

Occasionally, the magnetic field unit is expressed as webers per square meter ( ${\text{Wb/m}}^{2}$ ) instead of teslas, based on this definition. In many practical applications, the circuit of interest consists of a number N of tightly wound turns (see Figure 13.6). Each turn experiences the same magnetic flux. Therefore, the net magnetic flux through the circuits is N times the flux through one turn, and Faraday’s law is written as

$$
\epsilon =-\frac{d}{dt}(N\Phi _{\text{m}})=-N\frac{d\Phi _{\text{m}}}{dt}. \tag{13.3}
$$

Chunk `baae35e43a5bbb6d`, also answers, 13.1 Faraday's Law, definition

Faraday's Law. Faraday’s law: induced emf is created in a closed loop due to a change in magnetic flux through the loop

## Q57. Why does the induced current fight the change in magnetic flux that created it?

Section: 13.2 Lenz's Law
Answer confidence: confident
Why the primary chunk: Says the induced field opposes the change in flux.
Primary answer chunk: a7a48be56f2ed58d

Chunk `a7a48be56f2ed58d`, primary, 13.2 Lenz's Law, prose

Learning objectives

By the end of this section, you will be able to:
- Use Lenz’s law to determine the direction of induced emf whenever a magnetic flux changes
- Use Faraday’s law with Lenz’s law to determine the induced emf in a coil and in a solenoid

The direction in which the induced emf drives current around a wire loop can be found through the negative sign. However, it is usually easier to determine this direction with Lenz’s law, named in honor of its discoverer, Heinrich Lenz (1804–1865). (Faraday also discovered this law, independently of Lenz.) We state Lenz’s law as follows:

The direction of the induced emf drives current around a wire loop to always oppose the change in magnetic flux that causes the emf.

Lenz’s law can also be considered in terms of conservation of energy. If pushing a magnet into a coil causes current, the energy in that current must have come from somewhere. If the induced current causes a magnetic field opposing the increase in field of the magnet we pushed inward, then the situation is clear. We pushed a magnet against a field and did work on the system, and that showed up as current. If it were not the case that the induced field opposes the change in the flux, the magnet would be pulled in and produce a current without any work. Electric potential energy would have been created, violating the conservation of energy.

To determine an induced emf $\epsilon$, you first calculate the magnetic flux $\Phi _{\text{m}}$ and then obtain $d\Phi _{\text{m}}\text{/}dt.$ The magnitude of $\epsilon$ is given by $\epsilon =|d\Phi _{\text{m}}\text{/}dt|.$ Finally, you can apply Lenz’s law to determine the sense of $\epsilon$. This will be developed through examples that illustrate the following problem-solving strategy.

Problem-solving strategy: Lenz's Law

To use Lenz’s law to determine the directions of induced magnetic fields, currents, and emfs:

1. Make a sketch of the situation for use in visualizing and recording directions.
2. Determine the direction of the applied magnetic field $\vec{B}.$
3. Determine whether its magnetic flux is increasing or decreasing.
4. Now determine the direction of the induced magnetic field $\vec{B}.$ The induced magnetic field tries to reinforce a magnetic flux that is decreasing or opposes a magnetic flux that is increasing. Therefore, the induced magnetic field adds or subtracts to the applied magnetic field, depending on the change in magnetic flux.
5. Use right-hand rule 2 (RHR-2; see Magnetic Forces and Fields) to determine the direction of the induced current I that is responsible for the induced magnetic field $\vec{B}.$
6. The direction (or polarity) of the induced emf can now drive a conventional current in this direction.

Chunk `d0a46a6db87c43a0`, also answers, 13.2 Lenz's Law, definition

Lenz's Law. Lenz’s law: direction of an induced emf opposes the change in magnetic flux that produced it; this is the negative sign in Faraday’s law

## Q58. What is self-inductance?

Section: 14.2 Self-Inductance and Inductors
Answer confidence: confident
Why the primary chunk: Defines self-inductance by emf = -L dI/dt.
Primary answer chunk: 26d71994b033ddca

Chunk `26d71994b033ddca`, primary, 14.2 Self-Inductance and Inductors, prose

Learning objectives

By the end of this section, you will be able to:
- Correlate the rate of change of current to the induced emf created by that current in the same circuit
- Derive the self-inductance for a cylindrical solenoid
- Derive the self-inductance for a rectangular toroid

Mutual inductance arises when a current in one circuit produces a changing magnetic field that induces an emf in another circuit. But can the magnetic field affect the current in the original circuit that produced the field? The answer is yes, and this is the phenomenon called self-inductance.

Inductors

Figure 14.5 shows some of the magnetic field lines due to the current in a circular loop of wire. If the current is constant, the magnetic flux through the loop is also constant. However, if the current I were to vary with time—say, immediately after switch S is closed—then the magnetic flux $\Phi _{\text{m}}$ would correspondingly change. Then Faraday’s law tells us that an emf $\epsilon$ would be induced in the circuit, where

$$
\epsilon =-\frac{d\Phi _{\text{m}}}{dt}. \tag{14.6}
$$

Since the magnetic field due to a current-carrying wire is directly proportional to the current, the flux due to this field is also proportional to the current; that is,

$$
\Phi _{\text{m}}\propto I. \tag{14.7}
$$

Figure 14.5. A magnetic field is produced by the current I in the loop. If I were to vary with time, the magnetic flux through the loop would also vary and an emf would be induced in the loop.

This can also be written as

$$
\Phi _{\text{m}}=LI \tag{14.8}
$$

where the constant of proportionality L is known as the self-inductance of the wire loop. If the loop has N turns, this equation becomes

$$
N\Phi _{\text{m}}=LI. \tag{14.9}
$$

By convention, the positive sense of the normal to the loop is related to the current by the right-hand rule, so in Figure 14.5, the normal points downward. With this convention, $\Phi _{\text{m}}$ is positive in Equation 14.9, so L always has a positive value.

For a loop with N turns, $\epsilon =-Nd\Phi _{\text{m}}\text{/}dt,$ so the induced emf may be written in terms of the self-inductance as

$$
\epsilon =-L\frac{dI}{dt}. \tag{14.10}
$$

When using this equation to determine L, it is easiest to ignore the signs of $\epsilon \,\text{and}\,dI\text{/}dt,$ and calculate L as

$$
L=\frac{|\epsilon |}{|dI\text{/}dt|}.
$$

Since self-inductance is associated with the magnetic field produced by a current, any configuration of conductors possesses self-inductance. For example, besides the wire loop, a long, straight wire has self-inductance, as does a coaxial cable. A coaxial cable is most commonly used by the cable television industry and may also be found connecting to your cable modem. Coaxial cables are used due to their ability to transmit electrical signals with minimal distortions. Coaxial cables have two long cylindrical conductors that possess current and a self-inductance that may have undesirable effects.

Chunk `0d30d4c2a3d1df30`, also answers, 14.2 Self-Inductance and Inductors, prose

Summary

- Current changes in a device induce an emf in the device itself, called self-inductance,

$$ \epsilon =-L\frac{dI}{dt}, $$

where L is the self-inductance of the inductor and $dI\text{/}dt$ is the rate of change of current through it. The minus sign indicates that emf opposes the change in current, as required by Lenz’s law. The unit of self-inductance and inductance is the henry (H), where $1\,\text{H}=1\,\Omega \cdot \text{s}$.
- The self-inductance of a solenoid is

$$ L=\frac{\mu _{0}N^{2}A}{l}, $$

where N is its number of turns in the solenoid, A is its cross-sectional area, l is its length, and $\mu _{0}=4\pi \,\times \,{10}^{-7}\,\text{T}\cdot \text{m/A}$ is the permeability of free space.
- The self-inductance of a toroid is

$$ L=\frac{\mu _{0}N^{2}h}{2\pi }\,\ln \,\frac{R_{2}}{R_{1}}, $$

where N is its number of turns in the toroid, $R_{1}\,\text{and}\,R_{2}$ are the inner and outer radii of the toroid, h is the height of the toroid, and $\mu _{0}=4\pi \,\times \,{10}^{-7}\,\text{T}\cdot \text{m/A}$ is the permeability of free space.

## Q59. How can a transformer raise or lower an alternating voltage?

Section: 15.6 Transformers
Answer confidence: confident
Why the primary chunk: States the transformer equation Vs/Vp = Ns/Np.
Primary answer chunk: 77052ec09b838682

Chunk `77052ec09b838682`, primary, 15.6 Transformers, prose

$$
v_{\text{S}}(t)=\frac{N_{\text{S}}}{N_{\text{P}}}v_{\text{P}}(t). \tag{15.20}
$$

Hence, with appropriate values for $N_{\text{S}}\,\text{and}\,N_{\text{P}},$ the input voltage $v_{\text{P}}(t)$ may be “stepped up” $(N_{\text{S}}>N_{\text{P}})$ or “stepped down” ( $N_{\text{S}}<N_{\text{P}}$ ) to $v_{\text{S}}(t),$ the output voltage. This is often abbreviated as the transformer equation,

$$
\frac{V_{\text{S}}}{V_{\text{P}}}=\frac{N_{\text{S}}}{N_{\text{P}}}, \tag{15.21}
$$

which shows that the ratio of the secondary to primary voltages in a transformer equals the ratio of the number of turns in their windings. For a step-up transformer, which increases voltage and decreases current, this ratio is greater than one; for a step-down transformer, which decreases voltage and increases current, this ratio is less than one.

From the law of energy conservation, the power introduced at any instant by $v_{\text{P}}(t)$ to the primary winding must be equal to the power dissipated in the resistor of the secondary circuit; thus,

$$
i_{\text{P}}(t)v_{\text{P}}(t)=i_{\text{S}}(t)v_{\text{S}}(t).
$$

When combined with Equation 15.20, this gives

$$
i_{\text{S}}(t)=\frac{N_{\text{P}}}{N_{\text{S}}}i_{\text{P}}(t). \tag{15.22}
$$

If the voltage is stepped up, the current is stepped down, and vice versa.

Finally, we can use $i_{\text{S}}(t)=v_{\text{S}}(t)\text{/}R_{\text{S}}$, along with Equation 15.20 and Equation 15.22, to obtain

$$
v_{\text{P}}(t)=i_{\text{P}}[(\frac{N_{\text{P}}}{N_{\text{S}}})^{2}R_{\text{S}}],
$$

which tells us that the input voltage $v_{\text{P}}(t)$ “sees” not a resistance $R_{\text{S}}$ but rather a resistance

$$
R_{\text{P}}=(\frac{N_{\text{P}}}{N_{\text{S}}})^{2}R_{\text{S}}.
$$

Our analysis has been based on instantaneous values of voltage and current. However, the resulting equations are not limited to instantaneous values; they hold also for maximum and rms values.

Chunk `82c5ec29d38746e4`, also answers, 15.6 Transformers, definition

Transformers. transformer equation: equation showing that the ratio of the secondary to primary voltages in a transformer equals the ratio of the number of turns in their windings

## Q60. What did Maxwell add to Ampere's law so that a changing electric field could produce a magnetic field?

Section: 16.1 Maxwell's Equations and Electromagnetic Waves
Also acceptable: 16.2 Plane Electromagnetic Waves
Answer confidence: confident
Why the primary chunk: Explains the displacement current Maxwell added to Ampere's law.
Primary answer chunk: 9dd2191f50ee2b4c

Chunk `9dd2191f50ee2b4c`, primary, 16.1 Maxwell's Equations and Electromagnetic Waves, prose

$$
\Phi _{\text{E}}=\iint _{\text{Surface}\,S}\vec{E}\cdot d\vec{A}.
$$

The displacement current is analogous to a real current in Ampère’s law, entering into Ampère’s law in the same way. It is produced, however, by a changing electric field. It accounts for a changing electric field producing a magnetic field, just as a real current does, but the displacement current can produce a magnetic field even where no real current is present. When this extra term is included, the modified Ampère’s law equation becomes

$$
\oint _{C}\vec{B}\cdot d\vec{l}=\mu _{0}I+\epsilon _{0}\mu _{0}\frac{d\Phi _{\text{E}}}{dt} \tag{16.4}
$$

and is independent of the surface S through which the current I is measured.

We can now examine this modified version of Ampère’s law to confirm that it holds independent of whether the surface $S_{1}$ or the surface $S_{2}$ in Figure 16.3 is chosen. The electric field $\vec{E}$ corresponding to the flux $\Phi _{E}$ in Equation 16.3 is between the capacitor plates. Therefore, the $\vec{E}$ field and the displacement current through the surface $S_{1}$ are both zero, and Equation 16.2 takes the form

$$
\oint _{C}\vec{B}\cdot d\vec{l}=\mu _{0}I. \tag{16.5}
$$

We must now show that for surface $S_{2},$ through which no actual current flows, the displacement current leads to the same value $\mu _{0}I$ for the right side of the Ampère’s law equation. For surface $S_{2},$ the equation becomes

$$
\oint _{C}\vec{B}\cdot d\vec{l}=\mu _{0}\frac{d}{dt}[\epsilon _{0}\iint _{\text{Surface}\,S_{2}}\vec{E}\cdot d\vec{A}]. \tag{16.6}
$$

Gauss’s law for electric charge requires a closed surface and cannot ordinarily be applied to a surface like $S_{1}$ alone or $S_{2}$ alone. But the two surfaces $S_{1}$ and $S_{2}$ form a closed surface in Figure 16.3 and can be used in Gauss’s law. Because the electric field is zero on $S_{1}$, the flux contribution through $S_{1}$ is zero. This gives us

$$
\begin{aligned}\oiint _{\text{Surface}\,S_{1}+S_{2}}\vec{E}\cdot d\vec{A} & =\iint _{\text{Surface}\,S_{1}}\vec{E}\cdot d\vec{A}+\iint _{\text{Surface}\,S_{2}}\vec{E}\cdot d\vec{A} \\ & =0+\iint _{\text{Surface}\,S_{2}}\vec{E}\cdot d\vec{A} \\ & =\iint _{\text{Surface}\,S_{2}}\vec{E}\cdot d\vec{A}.\end{aligned}
$$

Therefore, we can replace the integral over $S_{2}$ in Equation 16.6 with the closed Gaussian surface $S_{1}+S_{2}$ and apply Gauss’s law to obtain

Chunk `a6b21962c1c2831e`, also answers, 16.1 Maxwell's Equations and Electromagnetic Waves, definition

Maxwell's Equations and Electromagnetic Waves. displacement current: extra term in Maxwell’s equations that is analogous to a real current but accounts for a changing electric field producing a magnetic field, even when the real current is present

## Q61. What is Newton's second law?

Negative (mechanics). No answer chunk. Mechanics. This corpus is calculus volume 1 and university physics volume 2.

## Q62. Explain conservation of mechanical energy for a falling object.

Negative (mechanics). No answer chunk. Mechanics. Volume 2 mentions energy conservation only in passing.

## Q63. What is the period of a simple pendulum?

Negative (mechanics). No answer chunk. Mechanics. Pendulum appears only as a passing word, not the period formula.

## Q64. State the kinematic equation for velocity under constant acceleration.

Negative (mechanics). No answer chunk. Mechanics. No kinematics section in this corpus.

## Q65. How is linear momentum related to net force?

Negative (mechanics). No answer chunk. Mechanics. Momentum in volume 2 is radiation pressure, not p=mv.

## Q66. State the Fourier series of a square wave.

Negative (other_stem). No answer chunk. The phrase Fourier series does not appear. A later wave section mentions Fourier once.

## Q67. What is an eigenvalue of a square matrix?

Negative (other_stem). No answer chunk. Linear algebra. No eigenvalue section in this corpus.

## Q68. What is the probability density function of a normal distribution?

Negative (other_stem). No answer chunk. Probability. No normal-distribution section in this corpus.

## Q69. What is the structure of DNA?

Negative (other_stem). No answer chunk. Biology. No DNA section in this corpus.

## Q70. What is a binary search tree?

Negative (other_stem). No answer chunk. Computer science. No data-structure section in this corpus.

## Q71. What is the capital of France?

Negative (off_topic). No answer chunk. Off topic. The word France appears once in a magnetism history sentence.

## Q72. Who wrote Hamlet?

Negative (off_topic). No answer chunk. Off topic.

## Q73. How do I bake sourdough bread?

Negative (off_topic). No answer chunk. Off topic.

## Q74. What year did the first iPhone ship?

Negative (off_topic). No answer chunk. Off topic.

## Q75. What is the offside rule in soccer?

Negative (off_topic). No answer chunk. Off topic.
