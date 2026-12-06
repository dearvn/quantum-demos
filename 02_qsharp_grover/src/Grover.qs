// Grover search in Q#: find a secret n-bit key with ~(pi/4)*sqrt(2^n) oracle calls
// instead of ~2^n / 2 classical guesses.

import Std.Arrays.*;
import Std.Convert.*;
import Std.Math.*;
import Std.Measurement.*;

/// Flips the phase of |secret>.
operation PhaseOracle(secret : Int, register : Qubit[]) : Unit is Adj + Ctl {
    let bits = IntAsBoolArray(secret, Length(register)); // little-endian
    use target = Qubit();
    within {
        X(target);
        H(target); // target = |->, so flipping it kicks back a -1 phase
    } apply {
        ApplyControlledOnBitString(bits, X, register, target);
    }
}

/// Reflection about the uniform superposition.
operation Diffusion(register : Qubit[]) : Unit is Adj + Ctl {
    within {
        ApplyToEachA(H, register);
        ApplyToEachA(X, register);
    } apply {
        Controlled Z(Most(register), Tail(register));
    }
}

function OptimalIterations(nQubits : Int) : Int {
    Floor(PI() / 4.0 * Sqrt(IntAsDouble(1 <<< nQubits)))
}

/// Runs Grover search and returns the measured key.
operation GroverSearch(nQubits : Int, secret : Int) : Int {
    use register = Qubit[nQubits];
    ApplyToEach(H, register);
    for _ in 1..OptimalIterations(nQubits) {
        PhaseOracle(secret, register);
        Diffusion(register);
    }
    MeasureInteger(register)
}
