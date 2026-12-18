
#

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

#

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

#

#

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

#

#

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

#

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

#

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

#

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

#

#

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

#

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

#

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

#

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

#

#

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

#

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

"
"
"
S
u
b
a
g
e
n
t

i
m
p
l
e
m
e
n
t
a
t
i
o
n
s

f
o
r

b
e
r
g
_
a
g
e
n
t
s
.

I
m
p
o
r
t

o
r
d
e
r

m
a
t
t
e
r
s

h
e
r
e
:

`
`
f
a
c
t
o
r
y
`
`

m
u
s
t

l
o
a
d

b
e
f
o
r
e

`
`
g
u
a
r
d
i
a
n
`
`

s
o

t
h
a
t

`
`
c
o
r
e
.
i
n
t
e
r
f
a
c
e
`
`

i
s

f
u
l
l
y

i
n
i
t
i
a
l
i
z
e
d

b
e
f
o
r
e

t
h
e

o
r
c
h
e
s
t
r
a
t
o
r

(
l
o
a
d
e
d

v
i
a

`
`
c
o
r
e
.
h
a
r
n
e
s
s
`
`
)

i
m
p
o
r
t
s

f
r
o
m

`
`
a
g
e
n
t
s
.
g
u
a
r
d
i
a
n
`
`

-

o
t
h
e
r
w
i
s
e

a

c
i
r
c
u
l
a
r

i
m
p
o
r
t

b
i
t
e
s

a
t

m
o
d
u
l
e

l
o
a
d

t
i
m
e
.

"
"
"

f
r
o
m

_
_
f
u
t
u
r
e
_
_

i
m
p
o
r
t

a
n
n
o
t
a
t
i
o
n
s

#

O
r
d
e
r
:

f
a
c
t
o
r
y

f
i
r
s
t

(
p
r
e
-
l
o
a
d
s

c
o
r
e
.
i
n
t
e
r
f
a
c
e

v
i
a

c
o
r
e
.
_
_
i
n
i
t
_
_
)
,

#

t
h
e
n

g
u
a
r
d
i
a
n
,

i
m
p
l
e
m
e
n
t
a
t
i
o
n
,

p
l
a
n
n
e
r
,

c
u
r
a
t
o
r
.

f
r
o
m

b
e
r
g
_
a
g
e
n
t
s
.
a
g
e
n
t
_
u
t
i
l
i
t
i
e
s
.
f
a
c
t
o
r
y

i
m
p
o
r
t

D
E
F
A
U
L
T
_
S
Y
S
T
E
M
_
P
R
O
M
P
T

f
r
o
m

b
e
r
g
_
a
g
e
n
t
s
.
a
g
e
n
t
s
.
c
u
r
a
t
o
r

i
m
p
o
r
t

(

b
u
i
l
d
_
u
p
d
a
t
e
_
p
l
a
n
,

c
u
r
a
t
e
_
t
a
s
k
,

c
u
r
a
t
i
o
n
_
c
o
n
f
i
d
e
n
c
e
,

d
e
t
e
r
m
i
n
e
_
a
c
t
i
o
n
s
,

s
h
o
u
l
d
_
r
u
n
_
c
u
r
a
t
o
r
,

)

f
r
o
m

b
e
r
g
_
a
g
e
n
t
s
.
a
g
e
n
t
s
.
g
u
a
r
d
i
a
n

i
m
p
o
r
t

(

G
u
a
r
d
i
a
n
D
e
c
i
s
i
o
n
,

G
u
a
r
d
i
a
n
D
e
p
s
,

a
s
s
e
s
s
_
r
i
s
k
,

d
e
c
i
d
e
_
h
i
t
l
,

g
u
a
r
d
_
r
e
v
i
e
w
,

)

f
r
o
m

b
e
r
g
_
a
g
e
n
t
s
.
a
g
e
n
t
s
.
i
m
p
l
e
m
e
n
t
a
t
i
o
n

i
m
p
o
r
t

(

E
X
E
C
U
T
A
B
L
E
_
T
A
S
K
_
T
Y
P
E
S
,

I
M
P
L
E
M
E
N
T
A
T
I
O
N
_
A
G
E
N
T
_
N
A
M
E
,

A
g
e
n
t
D
e
p
s
,

C
o
m
p
l
e
x
i
t
y
L
e
v
e
l
,

P
l
a
n
S
t
e
p
,

e
s
t
i
m
a
t
e
_
c
o
n
f
i
d
e
n
c
e
,

p
l
a
n
_
s
t
e
p
s
_
f
o
r
,

)

f
r
o
m

b
e
r
g
_
a
g
e
n
t
s
.
a
g
e
n
t
s
.
p
l
a
n
n
e
r

i
m
p
o
r
t

(

P
l
a
n
n
e
r
,

P
l
a
n
n
e
r
D
e
p
s
,

S
u
b
t
a
s
k
,

b
u
i
l
d
_
p
l
a
n
,

d
e
c
o
m
p
o
s
e
,

e
s
t
i
m
a
t
e
_
c
o
m
p
l
e
x
i
t
y
,

o
r
d
e
r
_
s
u
b
t
a
s
k
s
,

p
l
a
n
_
d
e
p
t
h
,

)

_
_
a
l
l
_
_

=

[

"
D
E
F
A
U
L
T
_
S
Y
S
T
E
M
_
P
R
O
M
P
T
"
,

"
E
X
E
C
U
T
A
B
L
E
_
T
A
S
K
_
T
Y
P
E
S
"
,

"
I
M
P
L
E
M
E
N
T
A
T
I
O
N
_
A
G
E
N
T
_
N
A
M
E
"
,

"
A
g
e
n
t
D
e
p
s
"
,

"
C
o
m
p
l
e
x
i
t
y
L
e
v
e
l
"
,

"
G
u
a
r
d
i
a
n
D
e
c
i
s
i
o
n
"
,

"
G
u
a
r
d
i
a
n
D
e
p
s
"
,

"
P
l
a
n
S
t
e
p
"
,

"
P
l
a
n
n
e
r
"
,

"
P
l
a
n
n
e
r
D
e
p
s
"
,

"
S
u
b
t
a
s
k
"
,

"
a
s
s
e
s
s
_
r
i
s
k
"
,

"
b
u
i
l
d
_
p
l
a
n
"
,

"
b
u
i
l
d
_
u
p
d
a
t
e
_
p
l
a
n
"
,

"
c
u
r
a
t
e
_
t
a
s
k
"
,

"
c
u
r
a
t
i
o
n
_
c
o
n
f
i
d
e
n
c
e
"
,

"
d
e
c
i
d
e
_
h
i
t
l
"
,

"
d
e
c
o
m
p
o
s
e
"
,

"
d
e
t
e
r
m
i
n
e
_
a
c
t
i
o
n
s
"
,

"
e
s
t
i
m
a
t
e
_
c
o
m
p
l
e
x
i
t
y
"
,

"
e
s
t
i
m
a
t
e
_
c
o
n
f
i
d
e
n
c
e
"
,

"
g
u
a
r
d
_
r
e
v
i
e
w
"
,

"
o
r
d
e
r
_
s
u
b
t
a
s
k
s
"
,

"
p
l
a
n
_
d
e
p
t
h
"
,

"
p
l
a
n
_
s
t
e
p
s
_
f
o
r
"
,

"
s
h
o
u
l
d
_
r
u
n
_
c
u
r
a
t
o
r
"
,

]

