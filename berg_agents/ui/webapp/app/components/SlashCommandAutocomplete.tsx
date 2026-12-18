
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
F
i
l
t
e
r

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
-
a
r
i
a
-
c
o
m
p
o
n
e
n
t
s
"
;

i
m
p
o
r
t

*

a
s

R
e
a
c
t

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

i
m
p
o
r
t

{

R
i
T
e
r
m
i
n
a
l
B
o
x
L
i
n
e
,

R
i
T
o
o
l
s
L
i
n
e

}

f
r
o
m

"
@
r
e
m
i
x
i
c
o
n
/
r
e
a
c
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

C
o
m
m
a
n
d
,

C
o
m
m
a
n
d
E
m
p
t
y
,

C
o
m
m
a
n
d
G
r
o
u
p
,

C
o
m
m
a
n
d
I
n
p
u
t
,

C
o
m
m
a
n
d
I
t
e
m
,

C
o
m
m
a
n
d
L
i
s
t
,

}

f
r
o
m

"
@
/
c
o
m
p
o
n
e
n
t
s
/
u
i
/
c
o
m
m
a
n
d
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

S
l
a
s
h
C
o
m
m
a
n
d
I
t
e
m

{

n
a
m
e
:

s
t
r
i
n
g
;

d
e
s
c
r
i
p
t
i
o
n
:

s
t
r
i
n
g
;

}

i
n
t
e
r
f
a
c
e

S
l
a
s
h
C
o
m
m
a
n
d
P
a
l
e
t
t
e
P
r
o
p
s

{

c
o
m
m
a
n
d
s
:

S
l
a
s
h
C
o
m
m
a
n
d
I
t
e
m
[
]
;

q
u
e
r
y
:

s
t
r
i
n
g
;

o
n
S
e
l
e
c
t
:

(
c
o
m
m
a
n
d
:

S
l
a
s
h
C
o
m
m
a
n
d
I
t
e
m
)

=
>

v
o
i
d
;

o
n
C
l
o
s
e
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

c
o
n
s
t

S
Y
S
T
E
M
_
C
O
M
M
A
N
D
S

=

n
e
w

S
e
t
(
[

"
/
h
e
l
p
"
,

"
/
a
g
e
n
t
s
"
,

"
/
c
l
e
a
r
"
,

"
/
m
e
m
o
r
y
"
,

"
/
s
k
i
l
l
s
"
,

"
/
m
c
p
s
"
,

"
/
e
x
i
t
"
,

]
)
;

e
x
p
o
r
t

f
u
n
c
t
i
o
n

S
l
a
s
h
C
o
m
m
a
n
d
P
a
l
e
t
t
e
(
{

c
o
m
m
a
n
d
s
,

q
u
e
r
y
,

o
n
S
e
l
e
c
t
,

o
n
C
l
o
s
e
,

}
:

S
l
a
s
h
C
o
m
m
a
n
d
P
a
l
e
t
t
e
P
r
o
p
s
)

{

c
o
n
s
t

{

c
o
n
t
a
i
n
s

}

=

u
s
e
F
i
l
t
e
r
(
{

s
e
n
s
i
t
i
v
i
t
y
:

"
b
a
s
e
"

}
)
;

c
o
n
s
t

s
y
s
t
e
m
C
o
m
m
a
n
d
s

=

R
e
a
c
t
.
u
s
e
M
e
m
o
(

(
)

=
>

c
o
m
m
a
n
d
s
.
f
i
l
t
e
r
(
(
c
)

=
>

S
Y
S
T
E
M
_
C
O
M
M
A
N
D
S
.
h
a
s
(
c
.
n
a
m
e
)
)
,

[
c
o
m
m
a
n
d
s
]
,

)
;

c
o
n
s
t

t
o
o
l
C
o
m
m
a
n
d
s

=

R
e
a
c
t
.
u
s
e
M
e
m
o
(

(
)

=
>

c
o
m
m
a
n
d
s
.
f
i
l
t
e
r
(
(
c
)

=
>

!
S
Y
S
T
E
M
_
C
O
M
M
A
N
D
S
.
h
a
s
(
c
.
n
a
m
e
)
)
,

[
c
o
m
m
a
n
d
s
]
,

)
;

/
/

S
y
n
c

s
e
a
r
c
h

s
t
a
t
e

w
i
t
h

t
h
e

c
h
a
t

b
o
x

i
n
p
u
t

(
s
t
r
i
p

l
e
a
d
i
n
g

"
/
"
)

c
o
n
s
t

s
e
a
r
c
h

=

q
u
e
r
y
.
r
e
p
l
a
c
e
(
/
^
\
/
/
,

"
"
)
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
m
b
-
1
.
5

s
h
r
i
n
k
-
0

r
o
u
n
d
e
d
-
l
g

b
o
r
d
e
r

b
g
-
p
o
p
o
v
e
r

t
e
x
t
-
p
o
p
o
v
e
r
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
a
d
o
w
-
m
d
"

o
n
K
e
y
D
o
w
n
=
{
(
e
)

=
>

{

i
f

(
e
.
k
e
y

=
=
=

"
E
s
c
a
p
e
"
)

{

e
.
p
r
e
v
e
n
t
D
e
f
a
u
l
t
(
)
;

o
n
C
l
o
s
e
(
)
;

}

}
}

>

<
C
o
m
m
a
n
d

/
/

T
h
e

c
h
a
t

i
n
p
u
t

I
S

t
h
e

s
e
a
r
c
h
:

i
t

i
s

h
a
n
d
e
d

t
o

t
h
e

p
a
l
e
t
t
e

a
s

t
h
e

/
/

A
u
t
o
c
o
m
p
l
e
t
e
'
s

c
o
n
t
r
o
l
l
e
d

i
n
p
u
t

v
a
l
u
e
,

s
o

o
n
e

c
a
r
e
t
,

o
n
e

s
o
u
r
c
e
.

/
/

d
i
s
a
b
l
e
A
u
t
o
F
o
c
u
s
F
i
r
s
t

k
e
e
p
s

t
h
e

c
a
r
e
t

i
n

t
h
e

c
h
a
t

b
o
x

i
n
s
t
e
a
d

o
f

/
/

j
u
m
p
i
n
g

i
n
t
o

t
h
e

l
i
s
t

a
f
t
e
r

e
v
e
r
y

k
e
y
s
t
r
o
k
e
.

d
i
s
a
b
l
e
A
u
t
o
F
o
c
u
s
F
i
r
s
t

f
i
l
t
e
r
=
{
(
t
e
x
t
V
a
l
u
e
,

i
n
p
u
t
V
a
l
u
e
)

=
>

c
o
n
t
a
i
n
s
(
t
e
x
t
V
a
l
u
e
,

i
n
p
u
t
V
a
l
u
e
)
}

i
n
p
u
t
V
a
l
u
e
=
{
s
e
a
r
c
h
}

>

{
/
*

T
h
e

c
h
a
t

i
n
p
u
t

i
s

t
h
e

s
e
a
r
c
h
:

t
h
i
s

p
a
l
e
t
t
e

o
w
n
s

n
o

b
o
x

o
f

i
t
s

o
w
n
.

T
h
e

i
n
p
u
t

t
h
e

A
u
t
o
c
o
m
p
l
e
t
e

n
e
e
d
s

i
s

s
a
t
i
s
f
i
e
d

i
n
v
i
s
i
b
l
y
,

a
n
d

t
h
e

p
a
l
e
t
t
e

s
h
o
w
s

o
n
l
y

t
h
e

c
o
m
m
a
n
d
s
.

*
/
}

<
C
o
m
m
a
n
d
I
n
p
u
t

h
i
d
d
e
n

/
>

<
C
o
m
m
a
n
d
L
i
s
t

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
m
a
x
-
h
-
5
6
"

/
/

T
h
e

e
m
p
t
y

s
t
a
t
e

b
e
l
o
n
g
s

t
o

t
h
e

c
o
l
l
e
c
t
i
o
n
'
s

o
w
n

s
l
o
t
,

w
h
i
c
h

/
/

i
s

w
h
e
r
e

R
e
a
c
t

A
r
i
a

r
e
n
d
e
r
s

i
t

w
h
e
n

t
h
e

f
i
l
t
e
r

m
a
t
c
h
e
d

/
/

n
o
t
h
i
n
g
.

I
t

u
s
e
d

t
o

b
e

a

c
h
i
l
d

o
f

t
h
e

l
i
s
t
,

w
h
e
r
e

t
h
e

M
e
n
u

/
/

c
o
l
l
e
c
t
e
d

i
t

a
s

a
n

e
n
t
r
y

-

a
n
d

t
h
e

w
h
o
l
e

p
a
l
e
t
t
e

c
a
m
e

u
p

/
/

e
m
p
t
y
.

r
e
n
d
e
r
E
m
p
t
y
S
t
a
t
e
=
{
(
)

=
>

(

<
C
o
m
m
a
n
d
E
m
p
t
y
>
N
o

m
a
t
c
h
i
n
g

c
o
m
m
a
n
d
s
.
<
/
C
o
m
m
a
n
d
E
m
p
t
y
>

)
}

>

{
s
y
s
t
e
m
C
o
m
m
a
n
d
s
.
l
e
n
g
t
h

>

0

&
&

(

<
C
o
m
m
a
n
d
G
r
o
u
p

h
e
a
d
i
n
g
=
"
S
y
s
t
e
m
"
>

{
s
y
s
t
e
m
C
o
m
m
a
n
d
s
.
m
a
p
(
(
c
m
d
)

=
>

(

<
C
o
m
m
a
n
d
I
t
e
m

k
e
y
=
{
c
m
d
.
n
a
m
e
}

i
d
=
{
c
m
d
.
n
a
m
e
}

t
e
x
t
V
a
l
u
e
=
{
`
$
{
c
m
d
.
n
a
m
e
}

$
{
c
m
d
.
d
e
s
c
r
i
p
t
i
o
n
}
`
}

o
n
A
c
t
i
o
n
=
{
(
)

=
>

o
n
S
e
l
e
c
t
(
c
m
d
)
}

>

<
R
i
T
e
r
m
i
n
a
l
B
o
x
L
i
n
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
s
i
z
e
-
3
.
5

s
h
r
i
n
k
-
0

t
e
x
t
-
p
r
i
m
a
r
y
"

/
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

f
o
n
t
-
s
e
m
i
b
o
l
d
"
>

{
c
m
d
.
n
a
m
e
}

<
/
s
p
a
n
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
t
r
u
n
c
a
t
e

t
e
x
t
-
x
s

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
"
>

{
c
m
d
.
d
e
s
c
r
i
p
t
i
o
n
}

<
/
s
p
a
n
>

<
/
C
o
m
m
a
n
d
I
t
e
m
>

)
)
}

<
/
C
o
m
m
a
n
d
G
r
o
u
p
>

)
}

{
t
o
o
l
C
o
m
m
a
n
d
s
.
l
e
n
g
t
h

>

0

&
&

(

<
C
o
m
m
a
n
d
G
r
o
u
p

h
e
a
d
i
n
g
=
"
A
g
e
n
t

T
o
o
l
s
"
>

{
t
o
o
l
C
o
m
m
a
n
d
s
.
m
a
p
(
(
c
m
d
)

=
>

(

<
C
o
m
m
a
n
d
I
t
e
m

k
e
y
=
{
c
m
d
.
n
a
m
e
}

i
d
=
{
c
m
d
.
n
a
m
e
}

t
e
x
t
V
a
l
u
e
=
{
`
$
{
c
m
d
.
n
a
m
e
}

$
{
c
m
d
.
d
e
s
c
r
i
p
t
i
o
n
}
`
}

o
n
A
c
t
i
o
n
=
{
(
)

=
>

o
n
S
e
l
e
c
t
(
c
m
d
)
}

>

<
R
i
T
o
o
l
s
L
i
n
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
s
i
z
e
-
3
.
5

s
h
r
i
n
k
-
0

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
"

/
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

f
o
n
t
-
s
e
m
i
b
o
l
d
"
>

{
c
m
d
.
n
a
m
e
}

<
/
s
p
a
n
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
t
r
u
n
c
a
t
e

t
e
x
t
-
x
s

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
"
>

{
c
m
d
.
d
e
s
c
r
i
p
t
i
o
n
}

<
/
s
p
a
n
>

<
/
C
o
m
m
a
n
d
I
t
e
m
>

)
)
}

<
/
C
o
m
m
a
n
d
G
r
o
u
p
>

)
}

<
/
C
o
m
m
a
n
d
L
i
s
t
>

<
/
C
o
m
m
a
n
d
>

<
/
d
i
v
>

)
;

}

