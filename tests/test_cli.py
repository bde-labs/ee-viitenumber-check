import os
import sys
import unittest
from unittest import mock

from ee_viitenumber_check import cli


class Tests(unittest.TestCase):
    def run_main(self, args, data=b''):
        with mock.patch.object(sys, 'argv', ['program'] + args), \
             mock.patch.object(sys, 'stdout') as out, \
             mock.patch.object(sys, 'stderr') as err, \
             mock.patch.object(os, 'read', return_value=data):
            result = cli.main()
            return result, ''.join(call.args[0] for call in out.write.call_args_list), ''.join(call.args[0] for call in err.write.call_args_list)

    def run_module(self, module, args, columns='80', data=b''):
        read_in, write_in = os.pipe()
        read_out, write_out = os.pipe()
        read_err, write_err = os.pipe()
        pid = os.fork()
        if pid == 0:
            os.close(write_in)
            os.dup2(read_in, 0)
            os.close(read_in)
            os.close(read_out)
            os.close(read_err)
            os.dup2(write_out, 1)
            os.dup2(write_err, 2)
            os.close(write_out)
            os.close(write_err)
            os.execve(sys.executable, [sys.executable, '-B', '-m', module] + args, {'COLUMNS': columns})
        os.close(read_in)
        os.write(write_in, data)
        os.close(write_in)
        os.close(write_out)
        os.close(write_err)
        out = os.read(read_out, 4096).decode()
        err = os.read(read_err, 4096).decode()
        os.close(read_out)
        os.close(read_err)
        _, status = os.waitpid(pid, 0)
        return os.waitstatus_to_exitcode(status), out, err

    def verdict(self, data, expected):
        code, out, err = self.run_main(['-'], data)
        self.assertEqual((code, out, err), (0, 'ee-viitenumber-check ' + data.rstrip(b'\n').decode() + '\n', '') if expected == 'pass' else (1, 'error ' + expected + '\n', ''))

    def test_no_args_usage(self): self.assertEqual(self.run_main([]), (2, '', cli.USAGE))
    def test_extra_arg_usage(self): self.assertEqual(self.run_main(['a', 'b']), (2, '', cli.USAGE))
    def test_unknown_flag_usage(self): self.assertEqual(self.run_main(['-x']), (2, '', cli.USAGE))
    def test_newline_in_unknown_arg_one_stderr_line(self): self.assertEqual(self.run_main(['-x\ny']), (2, '', cli.USAGE))
    def test_double_dash_usage(self): self.assertEqual(self.run_main(['--']), (2, '', cli.USAGE))
    def test_help_short(self): self.assertEqual(self.run_main(['-h']), (0, cli.HELP, ''))
    def test_help_long(self): self.assertEqual(self.run_main(['--help']), (0, cli.HELP, ''))
    def test_help_columns_40_and_80(self):
        for columns in ('40', '80'):
            code, out, err = self.run_module('ee_viitenumber_check', ['--help'], columns)
            self.assertEqual((code, ' '.join(out.split()), err), (0, 'ee-viitenumber-check <file> Check one saved Estonian reference number. The last digit is the 7-3-1 check digit.', ''))
    def test_stdin_dash_clean(self): self.assertEqual(self.run_module('ee_viitenumber_check', ['-'], data=b'121312952\n'), (0, 'ee-viitenumber-check 121312952\n', ''))
    def test_missing_path_unreadable(self): self.assertEqual(self.run_module('ee_viitenumber_check', ['missing-file']), (1, 'error unreadable\n', ''))
    def test_directory_unreadable(self): self.assertEqual(self.run_module('ee_viitenumber_check', ['samples']), (1, 'error unreadable\n', ''))
    def test_symlink_unreadable_via_mock(self):
        with mock.patch.object(os, 'lstat', return_value=mock.Mock(st_mode=0o120777)), mock.patch.object(os, 'open') as opened:
            self.assertEqual(self.run_main(['link']), (1, 'error unreadable\n', ''))
            opened.assert_not_called()
    def test_oserror_unreadable(self):
        with mock.patch.object(os, 'read', side_effect=OSError):
            with mock.patch.object(sys, 'argv', ['program', '-']), mock.patch.object(sys, 'stdout') as out:
                self.assertEqual(cli.main(), 1)
                self.assertEqual(''.join(c.args[0] for c in out.write.call_args_list), 'error unreadable\n')
        with mock.patch.object(os, 'lstat', return_value=mock.Mock(st_mode=0o100644)), mock.patch.object(os, 'open', side_effect=OSError):
            self.assertEqual(self.run_main(['file']), (1, 'error unreadable\n', ''))
    def test_module_main(self): self.assertEqual(self.run_module('ee_viitenumber_check', ['samples/clean.txt']), (0, 'ee-viitenumber-check 121312952\n', ''))
    def test_module_cli(self): self.assertEqual(self.run_module('ee_viitenumber_check.cli', ['samples/clean.txt']), (0, 'ee-viitenumber-check 121312952\n', ''))
    def test_clean_sample(self): self.assertEqual(self.run_module('ee_viitenumber_check', ['samples/clean.txt']), (0, 'ee-viitenumber-check 121312952\n', ''))
    def test_fail_sample(self): self.assertEqual(self.run_module('ee_viitenumber_check', ['samples/fail.txt']), (1, 'error bad-check\n', ''))
    def test_raw_product_fourteen(self): self.verdict(b'121312951', 'bad-check')
    def test_weights_from_the_right(self):
        self.verdict(b'123', 'pass'); self.verdict(b'127', 'bad-check')
    def test_sum_10_digit_0(self):
        self.verdict(b'110', 'pass'); self.verdict(b'111', 'bad-check')
    def test_sum_20_digit_0(self): self.verdict(b'220', 'pass')
    def test_sum_0_digit_0(self):
        self.verdict(b'00', 'pass'); self.verdict(b'01', 'bad-check')
    def test_every_remainder_0_through_9(self):
        for number in (b'00', b'39', b'68', b'97', b'26', b'55', b'84', b'13', b'42', b'71'): self.verdict(number, 'pass')
    def test_body_len_16(self): self.verdict(b'10000000000000003', 'pass')
    def test_body_len_17(self): self.verdict(b'100000000000000007', 'pass')
    def test_body_len_18(self): self.verdict(b'1000000000000000009', 'pass')
    def test_body_len_19(self): self.verdict(b'10000000000000000003', 'pass')
    def test_body_len_20_bad_length(self): self.verdict(b'0' * 21, 'bad-length')
    def test_empty_bad_length(self): self.verdict(b'', 'bad-length')
    def test_lone_lf_bad_length(self): self.verdict(b'\n', 'bad-length')
    def test_one_digit_bad_length(self): self.verdict(b'1', 'bad-length')
    def test_space_bad_char(self): self.verdict(b'1 0', 'bad-char')
    def test_letter_bad_char(self): self.verdict(b'1a0', 'bad-char')
    def test_hyphen_bad_char(self): self.verdict(b'1-0', 'bad-char')
    def test_crlf_bad_char(self): self.verdict(b'110\x0d\x0a', 'bad-char')
    def test_second_lf_bad_char(self): self.verdict(b'110\n\n', 'bad-char')
    def test_non_ascii_digit_bad_char(self): self.verdict(b'\xd9\xa1', 'bad-char')
    def test_nul_bad_char(self): self.verdict(b'11\x00', 'bad-char')
    def test_trailing_lf_matches_bare(self): self.assertEqual(self.run_main(['-'], b'121312952'), self.run_main(['-'], b'121312952\n'))
    def test_leading_zeros_kept(self):
        for number in (b'0110', b'110', b'01106', b'1106'): self.verdict(number, 'pass')
    def test_exactly_64_digits_bad_length(self): self.verdict(b'0' * 64, 'bad-length')
    def test_exactly_64_letters_bad_char(self): self.verdict(b'A' * 64, 'bad-char')
    def test_65_digits_too_large(self): self.verdict(b'0' * 65, 'too-large')
    def test_65_letters_too_large(self): self.verdict(b'A' * 65, 'too-large')
    def test_65th_byte_before_allowlist(self): self.verdict(b'121312952\n' + b'A' * 55, 'too-large')
    def test_fifo_unreadable_via_mock(self):
        with mock.patch.object(os, 'lstat', return_value=mock.Mock(st_mode=0o010644)), mock.patch.object(os, 'open') as opened:
            self.assertEqual(self.run_main(['fifo']), (1, 'error unreadable\n', ''))
            opened.assert_not_called()


if __name__ == '__main__':
    unittest.main()
