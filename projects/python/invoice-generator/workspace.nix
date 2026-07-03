{...}: {
  perSystem = {pkgs, ...}: let
    python-env = pkgs.python3.withPackages (p: [
      p.fpdf2
      p.dateutil
    ]);

    invoice-generator = pkgs.writeShellApplication {
      name = "invoice-generator";
      runtimeInputs = [python-env];
      text = ''
        export PYTHONPATH=${./.}
        python3 ${./invoice.py} "$@"
      '';
    };
  in {
    packages = {
      inherit invoice-generator;
    };
    apps = {
      invoice-generator.program = invoice-generator;
    };
    checks = {
      invoice-tests =
        pkgs.runCommand "invoice-tests" {
          nativeBuildInputs = [(pkgs.python3.withPackages (p: [p.fpdf2 p.pytest p.dateutil]))];
        } ''
          export PYTHONPATH=${./.}
          pytest ${./tests}
          touch $out
        '';
    };
  };
}
