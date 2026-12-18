
/
*

*

B
e
r
g

A
g
e
n
t
s

i
s

a

s
o
p
h
i
s
t
i
c
a
t
e
d

m
u
l
t
i
-
a
g
e
n
t

s
y
s
t
e
m

b
u
i
l
t

w
i
t
h

a

m
o
d
u
l
a
r
,

e
x
t
e
n
s
i
b
l
e

a
r
c
h
i
t
e
c
t
u
r
e
.

*

T
h
e

s
y
s
t
e
m

f
o
l
l
o
w
s

a

h
a
r
n
e
s
s
-
b
a
s
e
d

e
x
e
c
u
t
i
o
n

m
o
d
e
l

w
i
t
h

m
u
l
t
i
p
l
e

s
p
e
c
i
a
l
i
z
e
d

a
g
e
n
t
s

w
o
r
k
i
n
g

t
o
g
e
t
h
e
r
.

*

*

C
o
p
y
r
i
g
h
t

(
C
)

2
0
2
6

S
o
f
i
a

B
i
l
l
g
e
r

B
e
r
g
s
t
r
ö
m

<
s
o
f
i
a
.
b
i
l
l
g
e
r
.
b
e
r
g
s
t
r
o
m
@
g
m
a
i
l
.
c
o
m
>

*

*

T
h
i
s

p
r
o
g
r
a
m

i
s

f
r
e
e

s
o
f
t
w
a
r
e
:

y
o
u

c
a
n

r
e
d
i
s
t
r
i
b
u
t
e

i
t

a
n
d
/
o
r

m
o
d
i
f
y

*

i
t

u
n
d
e
r

t
h
e

t
e
r
m
s

o
f

t
h
e

G
N
U

A
f
f
e
r
o

G
e
n
e
r
a
l

P
u
b
l
i
c

L
i
c
e
n
s
e

a
s

*

p
u
b
l
i
s
h
e
d

b
y

t
h
e

F
r
e
e

S
o
f
t
w
a
r
e

F
o
u
n
d
a
t
i
o
n
,

e
i
t
h
e
r

v
e
r
s
i
o
n

3

o
f

t
h
e

*

L
i
c
e
n
s
e
,

o
r

(
a
t

y
o
u
r

o
p
t
i
o
n
)

a
n
y

l
a
t
e
r

v
e
r
s
i
o
n
.

*

*

T
h
i
s

p
r
o
g
r
a
m

i
s

d
i
s
t
r
i
b
u
t
e
d

i
n

t
h
e

h
o
p
e

t
h
a
t

i
t

w
i
l
l

b
e

u
s
e
f
u
l
,

*

b
u
t

W
I
T
H
O
U
T

A
N
Y

W
A
R
R
A
N
T
Y
;

w
i
t
h
o
u
t

e
v
e
n

t
h
e

i
m
p
l
i
e
d

w
a
r
r
a
n
t
y

o
f

*

M
E
R
C
H
A
N
T
A
B
I
L
I
T
Y

o
r

F
I
T
N
E
S
S

F
O
R

A

P
A
R
T
I
C
U
L
A
R

P
U
R
P
O
S
E
.

S
e
e

t
h
e

*

G
N
U

A
f
f
e
r
o

G
e
n
e
r
a
l

P
u
b
l
i
c

L
i
c
e
n
s
e

f
o
r

m
o
r
e

d
e
t
a
i
l
s
.

*

*

Y
o
u

s
h
o
u
l
d

h
a
v
e

r
e
c
e
i
v
e
d

a

c
o
p
y

o
f

t
h
e

G
N
U

A
f
f
e
r
o

G
e
n
e
r
a
l

P
u
b
l
i
c

L
i
c
e
n
s
e

*

a
l
o
n
g

w
i
t
h

t
h
i
s

p
r
o
g
r
a
m
.

I
f

n
o
t
,

s
e
e

<
h
t
t
p
s
:
/
/
g
n
u
.
o
r
g
/
l
i
c
e
n
s
e
s
/
a
g
p
l
-
3
.
0
.
h
t
m
l
>
.

*
/

"
u
s
e

c
l
i
e
n
t
"
;

i
m
p
o
r
t

{

u
s
e
S
t
a
t
e

}

f
r
o
m

"
r
e
a
c
t
"
;

e
x
p
o
r
t

i
n
t
e
r
f
a
c
e

T
o
o
l
C
a
r
d
P
r
o
p
s

{

/
*
*

N
a
m
e

o
f

t
h
e

t
o
o
l

(
e
.
g
.

'
r
e
a
d
_
f
i
l
e
'
,

'
w
r
i
t
e
_
f
i
l
e
'
)

*
/

t
o
o
l
:

s
t
r
i
n
g
;

/
*
*

R
a
w

i
n
p
u
t

a
r
g
u
m
e
n
t

s
t
r
i
n
g

(
o
p
t
i
o
n
a
l
)

*
/

i
n
p
u
t
?
:

s
t
r
i
n
g
;

/
*
*

O
u
t
p
u
t

f
r
o
m

t
h
e

t
o
o
l

(
a
n
y

J
S
O
N
-
s
e
r
i
a
l
i
z
a
b
l
e

v
a
l
u
e
)

*
/

o
u
t
p
u
t
?
:

u
n
k
n
o
w
n
;

/
*
*

W
h
e
t
h
e
r

t
h
e

c
a
r
d

s
t
a
r
t
s

e
x
p
a
n
d
e
d

*
/

e
x
p
a
n
d
e
d
?
:

b
o
o
l
e
a
n
;

/
*
*

T
o
o
l

e
x
e
c
u
t
i
o
n

s
t
a
t
e

(
e
.
g
.

"
o
u
t
p
u
t
-
a
v
a
i
l
a
b
l
e
"
,

"
a
p
p
r
o
v
a
l
-
r
e
q
u
e
s
t
e
d
"
)

*
/

s
t
a
t
e
?
:

s
t
r
i
n
g
;

/
*
*

C
a
l
l
b
a
c
k

t
o

t
o
g
g
l
e

e
x
p
a
n
s
i
o
n

(
o
p
t
i
o
n
a
l
)

*
/

o
n
T
o
g
g
l
e
?
:

(
)

=
>

v
o
i
d
;

}

/
*
*

*

C
o
m
p
a
c
t

c
o
l
l
a
p
s
i
b
l
e

r
o
w

f
o
r

o
n
e

t
o
o
l

c
a
l
l

a
n
d

i
t
s

r
e
s
u
l
t
.

*

C
o
l
l
a
p
s
e
d

i
t

i
s

a

s
i
n
g
l
e

s
l
i
m

l
i
n
e

(
l
a
b
e
l

+

s
t
a
t
u
s

+

t
w
o

s
m
a
l
l

*

b
u
t
t
o
n
s
)

s
o

s
t
a
c
k
e
d

c
a
l
l
s

t
a
k
e

~
1
5
%

o
f

t
h
e

o
l
d

c
a
r
d

s
p
a
c
e
.

*

E
x
p
a
n
d
e
d

o
u
t
p
u
t

s
c
r
o
l
l
s

i
n
s
i
d
e

a

c
a
p
p
e
d

b
o
x

s
o

o
n
e

b
i
g

r
e
s
u
l
t

*

c
a
n

n
e
v
e
r

p
u
s
h

t
h
e

c
o
n
v
e
r
s
a
t
i
o
n

o
u
t

o
f

v
i
e
w
.

*
/

e
x
p
o
r
t

c
o
n
s
t

T
o
o
l
C
a
r
d

=

(
{

t
o
o
l
,

i
n
p
u
t
,

o
u
t
p
u
t
,

e
x
p
a
n
d
e
d
,

s
t
a
t
e
,

o
n
T
o
g
g
l
e
,

}
:

T
o
o
l
C
a
r
d
P
r
o
p
s
)

=
>

{

c
o
n
s
t

[
o
p
e
n
,

s
e
t
O
p
e
n
]

=

u
s
e
S
t
a
t
e
(
e
x
p
a
n
d
e
d

?
?

f
a
l
s
e
)
;

c
o
n
s
t

[
c
o
p
i
e
d
,

s
e
t
C
o
p
i
e
d
]

=

u
s
e
S
t
a
t
e
(
f
a
l
s
e
)
;

c
o
n
s
t

t
o
g
g
l
e

=

(
)

=
>

{

s
e
t
O
p
e
n
(
(
p
r
e
v
)

=
>

!
p
r
e
v
)
;

o
n
T
o
g
g
l
e
?
.
(
)
;

}
;

c
o
n
s
t

o
u
t
p
u
t
T
e
x
t

=

t
y
p
e
o
f

o
u
t
p
u
t

=
=
=

"
s
t
r
i
n
g
"

?

o
u
t
p
u
t

:

J
S
O
N
.
s
t
r
i
n
g
i
f
y
(
o
u
t
p
u
t
,

n
u
l
l
,

2
)
;

c
o
n
s
t

c
o
p
y

=

a
s
y
n
c

(
)

=
>

{

t
r
y

{

a
w
a
i
t

n
a
v
i
g
a
t
o
r
.
c
l
i
p
b
o
a
r
d
.
w
r
i
t
e
T
e
x
t
(
o
u
t
p
u
t
T
e
x
t
)
;

s
e
t
C
o
p
i
e
d
(
t
r
u
e
)
;

s
e
t
T
i
m
e
o
u
t
(
(
)

=
>

s
e
t
C
o
p
i
e
d
(
f
a
l
s
e
)
,

1
5
0
0
)
;

}

c
a
t
c
h

{

/
/

C
l
i
p
b
o
a
r
d

u
n
a
v
a
i
l
a
b
l
e

(
p
e
r
m
i
s
s
i
o
n
s
,

i
n
s
e
c
u
r
e

c
o
n
t
e
x
t
)

-

n
o
-
o
p
.

}

}
;

r
e
t
u
r
n

(

<
d
i
v

c
l
a
s
s
N
a
m
e
=
"
r
o
u
n
d
e
d
-
m
d

b
o
r
d
e
r

b
o
r
d
e
r
-
b
o
r
d
e
r

b
g
-
s
u
r
f
a
c
e
-
s
o
f
t
/
5
0
"
>

<
d
i
v

c
l
a
s
s
N
a
m
e
=
"
f
l
e
x

i
t
e
m
s
-
c
e
n
t
e
r

g
a
p
-
2

p
x
-
2

p
y
-
1
"
>

<
s
p
a
n

c
l
a
s
s
N
a
m
e
=
"
f
o
n
t
-
m
o
n
o

t
e
x
t
-
x
s

t
r
u
n
c
a
t
e
"

t
i
t
l
e
=
{
t
o
o
l
}
>

🔧

{
t
o
o
l
}

<
/
s
p
a
n
>

{
s
t
a
t
e

&
&

(

<
s
p
a
n

c
l
a
s
s
N
a
m
e
=
"
t
e
x
t
-
[
1
1
p
x
]

t
e
x
t
-
m
u
t
e
d
-
f
o
r
e
g
r
o
u
n
d

s
h
r
i
n
k
-
0
"
>

·

{
s
t
a
t
e
}

<
/
s
p
a
n
>

)
}

<
s
p
a
n

c
l
a
s
s
N
a
m
e
=
"
f
l
e
x
-
1
"

/
>

<
b
u
t
t
o
n

a
r
i
a
-
l
a
b
e
l
=
{
o
p
e
n

?

`
H
i
d
e

$
{
t
o
o
l
}

d
e
t
a
i
l
s
`

:

`
S
h
o
w

$
{
t
o
o
l
}

d
e
t
a
i
l
s
`
}

c
l
a
s
s
N
a
m
e
=
"
t
e
x
t
-
[
1
1
p
x
]

t
e
x
t
-
m
u
t
e
d
-
f
o
r
e
g
r
o
u
n
d

h
o
v
e
r
:
t
e
x
t
-
f
o
r
e
g
r
o
u
n
d

c
u
r
s
o
r
-
p
o
i
n
t
e
r

s
h
r
i
n
k
-
0
"

t
y
p
e
=
"
b
u
t
t
o
n
"

o
n
C
l
i
c
k
=
{
t
o
g
g
l
e
}

>

{
o
p
e
n

?

"
H
i
d
e
"

:

"
S
h
o
w
"
}

<
/
b
u
t
t
o
n
>

{
o
u
t
p
u
t

!
=
=

u
n
d
e
f
i
n
e
d

&
&

(

<
b
u
t
t
o
n

a
r
i
a
-
l
a
b
e
l
=
{
`
C
o
p
y

$
{
t
o
o
l
}

o
u
t
p
u
t
`
}

c
l
a
s
s
N
a
m
e
=
"
t
e
x
t
-
[
1
1
p
x
]

t
e
x
t
-
m
u
t
e
d
-
f
o
r
e
g
r
o
u
n
d

h
o
v
e
r
:
t
e
x
t
-
f
o
r
e
g
r
o
u
n
d

c
u
r
s
o
r
-
p
o
i
n
t
e
r

s
h
r
i
n
k
-
0
"

t
y
p
e
=
"
b
u
t
t
o
n
"

o
n
C
l
i
c
k
=
{
c
o
p
y
}

>

{
c
o
p
i
e
d

?

"
C
o
p
i
e
d
!
"

:

"
C
o
p
y
"
}

<
/
b
u
t
t
o
n
>

)
}

<
/
d
i
v
>

{
o
p
e
n

&
&

(

<
d
i
v

c
l
a
s
s
N
a
m
e
=
"
f
l
e
x

f
l
e
x
-
c
o
l

g
a
p
-
1

p
x
-
2

p
b
-
1
.
5
"
>

{
i
n
p
u
t

&
&

(

<
p
r
e

c
l
a
s
s
N
a
m
e
=
"
f
o
n
t
-
m
o
n
o

b
g
-
s
u
r
f
a
c
e
-
s
o
f
t

p
-
1
.
5

r
o
u
n
d
e
d

t
e
x
t
-
[
1
1
p
x
]

o
v
e
r
f
l
o
w
-
a
u
t
o

m
a
x
-
h
-
[
5
0
v
h
]

w
h
i
t
e
s
p
a
c
e
-
p
r
e
-
w
r
a
p
"
>

{
i
n
p
u
t
}

<
/
p
r
e
>

)
}

{
o
u
t
p
u
t

!
=
=

u
n
d
e
f
i
n
e
d

&
&

(

<
p
r
e

c
l
a
s
s
N
a
m
e
=
"
f
o
n
t
-
m
o
n
o

b
g
-
s
u
r
f
a
c
e
-
s
o
f
t

p
-
1
.
5

r
o
u
n
d
e
d

t
e
x
t
-
[
1
1
p
x
]

o
v
e
r
f
l
o
w
-
a
u
t
o

m
a
x
-
h
-
[
5
0
v
h
]

w
h
i
t
e
s
p
a
c
e
-
p
r
e
-
w
r
a
p
"
>

{
o
u
t
p
u
t
T
e
x
t
}

<
/
p
r
e
>

)
}

<
/
d
i
v
>

)
}

<
/
d
i
v
>

)
;

}
;

e
x
p
o
r
t

d
e
f
a
u
l
t

T
o
o
l
C
a
r
d
;

