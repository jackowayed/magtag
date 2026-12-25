import unittest

from elevators import outage_text


class OutageTest(unittest.TestCase):
    def test_powell_skips_only_hallidie(self):
        html = """<ul><li>Powell Station</li></ul>
        <h3 id="Pow">Powell Station</h3><table><tbody>
        <tr><td><b>Elevator</b>Hallidie Plaza - Street Elevator</td>
        <td><span></span> Out of service</td></tr>
        <tr><td><b>Elevator</b>Market &amp; Ellis - Street Elevator</td>
        <td><span></span> Out of service</td></tr>
        </tbody></table>"""
        self.assertEqual(
            outage_text(html), "Muni elevators out\nPowell: Market & Ellis Street"
        )
