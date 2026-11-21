// ** PLEASE ONLY CHANGE THIS FILE WHERE INDICATED **
// In particular, do not change the names of the OPL variables.

int N = ...;
int L = ...;
int U = ...;
int T = ...;

int P[1..N] = ...;
int E[1..N] = ...;

// Define here your decision variables and
// any other auxiliary OPL variables you need.
// You can run an execute block if needed.

//>>>>>>>>>>>>>>>>

dvar boolean x[1..N];
dvar boolean s[1..N];

//<<<<<<<<<<<<<<<<

// You can run an execute block if needed.

execute {

//>>>>>>>>>>>>>>>>
    cplex.threads = 1;
    cplex.tilim = 1800;
    cplex.workmem = 2048;
    cplex.nodefileind = 3;
//<<<<<<<<<<<<<<<<
}

minimize  // Write here the objective function.

//>>>>>>>>>>>>>>>>
    sum(i in 1..N) E[i] * x[i];
//<<<<<<<<<<<<<<<<

subject to {

    // Write here the constraints.

    //>>>>>>>>>>>>>>>>

    s[1] >= x[1];
    forall (i in 2..N)
        s[i] >= x[i] - x[i-1];

    forall (i in 1..N)
        sum (k in maxl(1, i-L+1)..i) s[k] <= x[i];

    forall (i in N-L+2..N)
        s[i] == 0;

    forall (i in 1..N-U)
        sum (j in i..i+U) x[j] <= U;

    sum (i in 1..N) P[i] * x[i] >= T;

    //<<<<<<<<<<<<<<<<
}

// You can run an execute block if needed.

execute {

//>>>>>>>>>>>>>>>>
    writeln("STATUS: ", cplex.getCplexStatus(), " GAP: ", cplex.getMIPRelativeGap());
    var start = 0;
    for (var i = 1; i <= N; i++) {
        if (x[i] > 0.5) {
            if (start == 0) start = i;
        } else if (start > 0) {
            writeln(start, " ", i-1);
            start = 0;
        }
    }
    if (start > 0) writeln(start, " ", N);

//<<<<<<<<<<<<<<<<
}
