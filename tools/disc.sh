#!/bin/sh
# disc.sh NAME EXE FILE... : builds out/NAME.bin + .cue with the program and the data files (run from the project folder)
T=$(cd "$(dirname "$0")" && pwd); n=$1; x=$2; shift 2; f=out/$n.xml
{ echo '<?xml version="1.0" encoding="utf-8"?><iso_project image_name="'$n'.bin" cue_sheet="'$n'.cue"><track type="data"><identifiers system="PLAYSTATION" volume="SEEK" volume_set="SEEK" publisher="SEEK" data_preparer="MKPSXISO" application="PLAYSTATION"/><directory_tree>'
echo '<file name="SYSTEM.CNF" type="data" source="../src/system.cnf"/><file name="SLUS_999.99" type="data" source="../'$x'"/>'; for i; do echo '<file name="'$(basename $i)'" type="data" source="../'$i'"/>'; done; echo '<dummy sectors="1024"/></directory_tree></track></iso_project>'; } > $f
cd out && $T/mkpsxiso/mkpsxiso-2.30-$(uname -s)/bin/mkpsxiso -y -q $n.xml
